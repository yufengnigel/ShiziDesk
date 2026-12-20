"""Selection-based recording and scrolling. No audio or keyboard hooks."""

from languages import L

import os
import time
import desktop
import ctypes
from pathlib import Path
from ctypes import wintypes as wt
from PIL import Image, ImageDraw, GifImagePlugin
from PySide6.QtCore import QPoint, QRect, QTimer, Signal
from PySide6.QtGui import QCursor, Qt
from PySide6.QtWidgets import QWidget
from ui import INK, add, btn, horizontal, pil, txt
import core


def viewport(screen, region):
    frame = screen.grabWindow(0, region.left(), region.top(), region.width(), region.height()).toImage()
    if frame.isNull():
        raise ValueError(L("没有截取到这个区域"))
    frame.setDevicePixelRatio(1)
    return pil(frame)


def match_step(first, second):
    """Robust translation from textured horizontal stripes, excluding static headers and sidebars."""
    import numpy as np
    import cv2

    cv2.setNumThreads(1)
    if first.size != second.size:
        raise ValueError(L("选区尺寸已经改变"))
    w, h = first.size
    width = min(w, 440)

    def gray(im):
        return np.asarray(im.convert("L").resize((width, h)))

    a, b = gray(first), gray(second)
    if np.mean(cv2.absdiff(a, b)) < 0.55:
        return 0, 0
    side = int(width * 0.06)
    start, end = side, width - side
    band = max(12, min(55, h // 12))
    votes = {}
    for y in range(0, h - band, max(6, band // 2)):
        t = b[y : y + band, start:end]
        if t.std() < 5:
            continue
        sim = cv2.matchTemplate(a[:, start:end], t, cv2.TM_CCOEFF_NORMED)[:, 0]
        top = int(sim.argmax())
        score = float(sim[top])
        delta = top - y
        if delta < 3 or delta > h * 0.88 or score < 0.73 or sim[y] >= score - 0.015:
            continue
        votes[delta] = votes.get(delta, 0) + score
    if not votes:
        return None, 0
    delta = max(votes, key=lambda d: sum(votes.get(d + k, 0) for k in (-1, 0, 1)))
    candidates = [d for d in votes if abs(d - delta) <= 1]
    delta = max(candidates, key=votes.get)
    if votes[delta] < 1.45:
        return None, 0
    shifted = np.mean(cv2.absdiff(a[delta:, start:end], b[:-delta, start:end]), axis=1)
    candidates = np.where(shifted < 12)[0]
    if len(candidates) < (h - delta) * 0.33:
        return None, 0
    # Cut well within the common content, preserving only one fixed header and footer.
    best = min(candidates, key=lambda n: abs(n - (h - delta) // 2) + shifted[n])
    return delta, int(best)


class Stitcher:
    def __init__(self, first):
        self.previous = first.copy()
        self.image = first.copy()
        self.count = 1

    def push(self, im):
        step, seam = match_step(self.previous, im)
        if not step:
            return step
        w, h = self.image.size
        if (h + step) * w > core.MAX_PX or h + step > 30000:
            raise ValueError(L("已达到长图尺寸限制，请完成并分段处理"))
        result = Image.new("RGB", (w, h + step))
        result.paste(self.image)
        cut = h - self.previous.height + step + seam
        result.paste(im.crop((0, seam, w, im.height)), (0, cut))
        self.image = result
        self.previous = im.copy()
        self.count += 1
        return step


def scroll_at(point):
    """Send one wheel notch to the target under the selection, never move the cursor."""
    if not desktop.WINDOWS:
        return False
    u = ctypes.windll.user32
    u.WindowFromPoint.restype = wt.HWND
    u.WindowFromPoint.argtypes = [wt.POINT]
    handle = u.WindowFromPoint(wt.POINT(point.x(), point.y()))
    if not handle:
        return False
    pid = wt.DWORD()
    u.GetWindowThreadProcessId(wt.HWND(handle), ctypes.byref(pid))
    if pid.value == os.getpid():
        return False
    lp = (point.x() & 65535) | ((point.y() & 65535) << 16)
    return bool(u.PostMessageW(wt.HWND(handle), 0x20A, (-120 & 65535) << 16, lp))


class Movie:
    def __init__(self, path, size, fps):
        self.path = Path(path)
        self.part = self.path.with_name(".shizi-" + str(time.time_ns()) + self.path.suffix)
        self.gif = self.path.suffix.lower() == ".gif"
        self.fps = fps
        self.frames = 0
        self.stream = None
        scale = min(1, (960 if self.gif else 1920) / max(size))
        self.size = tuple(max(2, int(s * scale) // 2 * 2) for s in size)
        if self.gif:
            self.stream = self.part.open("xb")
        else:
            import cv2

            cv2.setNumThreads(1)
            self.stream = cv2.VideoWriter(
                str(self.part), cv2.VideoWriter_fourcc(*"mp4v"), fps, self.size
            )
            if not self.stream.isOpened():
                raise ValueError(L("MP4 编码器不可用，请使用 GIF 或更换本地路径。"))

    def push(self, im, cursor=None, clicked=False):
        import numpy as np

        sx = self.size[0] / im.width
        sy = self.size[1] / im.height
        im = im.convert("RGB").resize(self.size, Image.Resampling.BILINEAR)
        if cursor is not None:
            x, y = round(cursor[0] * sx), round(cursor[1] * sy)
            d = ImageDraw.Draw(im, "RGBA")
            if clicked:
                d.ellipse((x - 19, y - 19, x + 19, y + 19), (255, 134, 45, 72), (255, 99, 42, 255), 3)
            d.polygon(
                [
                    (x, y),
                    (x + 2, y + 18),
                    (x + 7, y + 13),
                    (x + 11, y + 21),
                    (x + 15, y + 19),
                    (x + 11, y + 11),
                    (x + 18, y + 11),
                ],
                "#13192b",
                "#ffffff",
                2,
            )
        if self.gif:
            frame = im.quantize(colors=128, method=Image.Quantize.FASTOCTREE)
            if not self.frames:
                for b in GifImagePlugin.getheader(frame, info={"loop": 0, "optimize": False})[0]:
                    self.stream.write(b)
            for b in GifImagePlugin.getdata(
                frame, duration=round(1000 / self.fps), include_color_table=True, disposal=1
            ):
                self.stream.write(b)
        else:
            self.stream.write(np.ascontiguousarray(np.asarray(im)[:, :, ::-1]))
        self.frames += 1

    def finish(self, keep=True):
        if not self.stream:
            return
        if self.gif:
            self.stream.write(b";")
            self.stream.close()
        else:
            self.stream.release()
        self.stream = None
        if keep and self.frames and self.part.exists() and self.part.stat().st_size > 50:
            self.part.replace(self.path)
        else:
            if self.part.is_file():
                self.part.unlink()
            if keep:
                raise ValueError(L("未录制到有效画面"))


def control_pos(geo, region, size):
    for x, y in [
        (region.x(), region.bottom() + 9),
        (region.x(), region.top() - size.height() - 9),
        (region.right() + 9, region.y()),
        (region.left() - size.width() - 9, region.y()),
        (geo.right() - size.width() - 8, geo.top() + 8),
    ]:
        loc = QPoint(
            max(geo.left(), min(x, geo.right() - size.width())),
            max(geo.top(), min(y, geo.bottom() - size.height())),
        )
        if not QRect(loc, size).intersects(region):
            return loc
    return geo.topLeft() + QPoint(12, 12)


class Session(QWidget):
    ended = Signal(object, str)

    def __init__(self, screen, global_region, kind, path="", effects=True):
        super().__init__(
            None,
            Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setStyleSheet("Session{background:white;border:1px solid #cbd0ea;}")
        self.screen = screen
        self.zone = global_region
        self.rect_in_screen = global_region.translated(-screen.geometry().topLeft())
        self.kind = kind
        self.effects = effects
        self.path = path
        self.scroll = kind in ("scroll", "manual")
        self.auto = desktop.WINDOWS and kind == "scroll"
        self.stale = 0
        self.last_click = 0
        self.n = 0
        self.paused = False
        self.done = False
        self.start_at = 0
        self.movie = None
        self.long = None
        controls = horizontal(self, 5, 6)
        self.caption = txt(L("准备中…"), 12, INK, True)
        self.caption.setMinimumWidth(158)
        self.toggle = btn(
            L("手动") if self.auto else L("自动") if self.scroll else L("暂停"),
            fn=self.flip,
            role="soft",
            h=30,
        )
        if self.scroll and not desktop.WINDOWS:
            self.toggle.hide()
        self.accept = btn(L("完成"), "check", lambda: self.finish(True), "primary", h=30)
        add(
            controls,
            self.caption,
            self.toggle,
            self.accept,
            btn("", "close", lambda: self.finish(False), tip=L("取消并放弃此次内容"), h=30),
        )
        self.adjustSize()
        self.move(control_pos(screen.availableGeometry(), self.zone, self.size()))
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.fps = 8 if kind == "gif" else 15

    def begin(self):
        # WDA_EXCLUDEFROMCAPTURE where supported. Controls are also placed outside the region.
        self.toggle.setEnabled(False)
        self.show()
        if desktop.WINDOWS:
            ctypes.windll.user32.SetWindowDisplayAffinity(wt.HWND(int(self.winId())), 0x11)
        QTimer.singleShot(430, self.start_timer)

    def start_timer(self):
        if self.done:
            return
        self.toggle.setEnabled(True)
        self.start_at = time.monotonic()
        self.tick()
        if not self.done:
            self.timer.start(525 if self.scroll else int(1000 / self.fps))

    def flip(self):
        if self.scroll:
            self.auto = not self.auto
            self.stale = 0
            self.toggle.setText(L("手动") if self.auto else L("自动"))
            self.caption.setText(L("自动向下滚动") if self.auto else L("请缓慢向下滚动"))
        else:
            self.paused = not self.paused
            self.toggle.setText(L("继续") if self.paused else L("暂停"))
            if self.paused:
                self.caption.setText(L("已暂停录制"))
                self.timer.stop()
                self.pause_time = time.monotonic()
            else:
                self.start_at += time.monotonic() - self.pause_time
                self.timer.start()

    def tick(self):
        if self.done or self.paused:
            return
        try:
            frame = viewport(self.screen, self.rect_in_screen)
            elapsed = time.monotonic() - self.start_at
            if self.scroll:
                if self.long is None:
                    self.long = Stitcher(frame)
                    growth = 1
                else:
                    growth = self.long.push(frame)
                if growth is None:
                    self.auto = False
                    self.toggle.setText(L("自动"))
                    self.caption.setText(L("重叠不足，向上回滚少许"))
                    if elapsed > 180:
                        self.finish(True)
                    return
                self.stale = self.stale + 1 if growth == 0 else 0
                if self.stale >= 3 and self.auto:
                    self.auto = False
                    self.toggle.setText(L("自动"))
                    self.caption.setText(L("已停滚，可手动补充或完成"))
                elif not self.stale:
                    self.caption.setText(
                        L("已拼接 {0} 屏 · {1} px", self.long.count, self.long.image.height)
                    )
                if self.auto:
                    k = self.screen.devicePixelRatio()
                    origin = self.screen.geometry().topLeft()
                    physical = origin + ((self.zone.center() - origin) * k)
                    if not scroll_at(physical):
                        self.flip()
                if elapsed > 180:
                    self.finish(True)
            else:
                if not self.movie:
                    self.movie = Movie(self.path, frame.size, self.fps)
                cur = None
                clicked = False
                if self.effects:
                    xy = QCursor.pos() - self.zone.topLeft()
                    cur = (
                        xy.x() * frame.width / self.zone.width(),
                        xy.y() * frame.height / self.zone.height(),
                    )
                    if desktop.WINDOWS and ctypes.windll.user32.GetAsyncKeyState(1) & 0x8000:
                        self.last_click = time.monotonic()
                    clicked = time.monotonic() - self.last_click < 0.28
                self.movie.push(frame, cur, clicked)
                # Duplicate only the few frames missed while encoding to keep wall time.
                for _ in range(min(4, max(0, int(elapsed * self.fps) - self.movie.frames))):
                    self.movie.push(frame, cur, clicked)
                self.caption.setText(
                    f"●   {self.kind.upper()}   {int(elapsed) // 60:02d}:{int(elapsed) % 60:02d}   ·   {self.fps} fps"
                )
                if elapsed >= (90 if self.movie.gif else 1800):
                    self.finish(True)
        except Exception as ex:
            self.finish(bool(self.long), str(ex))

    def finish(self, keep, error=""):
        if self.done:
            return
        self.done = True
        self.timer.stop()
        try:
            if self.movie:
                self.movie.finish(keep)
        except Exception as ex:
            error = str(ex)
        self.hide()
        self.ended.emit(
            self.long.image if self.long and keep else None,
            error or (L("已保存到 ") + self.path if keep and self.movie else ""),
        )
        self.deleteLater()

    def closeEvent(self, e):
        self.finish(False)
        e.accept()
