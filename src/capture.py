from languages import L
from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Signal
from PySide6.QtGui import (
    QColor,
    QIcon,
    QImage,
    QKeySequence,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    Qt,
)
from PySide6.QtWidgets import QApplication, QFrame, QInputDialog, QMenu, QPushButton, QWidget
from ui import add, btn, font, horizontal
import desktop
import ctypes
import math
from ctypes import wintypes as wt


def window_rects():
    # Enumerate only visible window bounds. No window titles or process data are collected.
    if not desktop.WINDOWS:
        return []
    rects = []
    user = ctypes.windll.user32

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def collect(hwnd, lp):
        hw = wt.HWND(hwnd)
        if not user.IsWindowVisible(hw) or user.IsIconic(hw):
            return True
        cloak = wt.DWORD()
        dwm = ctypes.windll.dwmapi
        if (
            dwm.DwmGetWindowAttribute(hw, 14, ctypes.byref(cloak), ctypes.sizeof(cloak)) == 0
            and cloak.value
        ):
            return True
        r = wt.RECT()
        if dwm.DwmGetWindowAttribute(hw, 9, ctypes.byref(r), ctypes.sizeof(r)) != 0:
            if not user.GetWindowRect(hw, ctypes.byref(r)):
                return True
        if r.right - r.left > 28 and r.bottom - r.top > 22:
            rects.append(QRect(r.left, r.top, r.right - r.left, r.bottom - r.top))
        return True

    user.EnumWindows(collect, 0)
    return rects


def inclusive_rect(a, b):
    return QRect(min(a.x(), b.x()), min(a.y(), b.y()), abs(a.x() - b.x()) + 1, abs(a.y() - b.y()) + 1)


def arrow(p, a, b, size=11):
    p.drawLine(a, b)
    rad = math.atan2(b.y() - a.y(), b.x() - a.x())
    for v in [rad + 0.51, rad - 0.51]:
        p.drawLine(QPointF(b), QPointF(b.x() - size * math.cos(v), b.y() - size * math.sin(v)))


def draw_marks(base, edits, k=1.0):
    img = base.copy()
    img.setDevicePixelRatio(1)
    count = 0
    for entry in edits:
        mode, a, b = entry[:3]
        a, b = QPointF(a) * k, QPointF(b) * k
        rec = QRectF(a, b).normalized()
        if mode == "马赛克":
            clipped = rec.toAlignedRect().intersected(img.rect())
            if clipped.isEmpty():
                continue
            part = img.copy(clipped).scaled(
                max(1, int(clipped.width() / 12 / k)),
                max(1, int(clipped.height() / 12 / k)),
                Qt.IgnoreAspectRatio,
                Qt.SmoothTransformation,
            )
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("#ff493f"), 3 * k, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        if mode == "矩形":
            p.drawRect(rec)
        elif mode == "箭头":
            arrow(p, a, b, 14 * k)
        elif mode == "圆形":
            p.drawEllipse(rec)
        elif mode == "文字":
            p.setFont(font(max(12, round(21 * k)), True))
            path = QPainterPath()
            path.addText(a + QPointF(0, 20 * k), p.font(), entry[3])
            p.setPen(QPen(QColor("white"), 3 * k, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(path)
            p.fillPath(path, QColor("#df2825"))
        elif mode == "画笔":
            points = [QPointF(v) * k for v in entry[3]]
            if len(points) > 1:
                p.drawPolyline(QPolygonF(points))
            else:
                p.drawPoint(a)
        elif mode == "序号":
            count += 1
            p.setBrush(QColor("#ff493f"))
            p.drawEllipse(a, 13 * k, 13 * k)
            p.setPen(Qt.white)
            p.setFont(font(max(12, round(15 * k)), True))
            p.drawText(
                QRectF(a.x() - 15 * k, a.y() - 15 * k, 30 * k, 30 * k), Qt.AlignCenter, str(count)
            )
        elif mode == "马赛克":
            p.drawImage(clipped, part)
        elif mode == "高亮":
            p.fillRect(rec, QColor(255, 220, 29, 115))
        p.end()
    return img


class Capture(QWidget):
    done = Signal(str, QImage)

    def __init__(self, im, geo, dpr=1, windows=(), edit=False):
        super().__init__(None, Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.Tool)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setWindowTitle(L("映字舟 · 选取区域"))
        self.orig = im
        self.orig.setDevicePixelRatio(1)
        self.geo = QRect(geo)
        self.setGeometry(geo)
        self.dpr = dpr
        self.winrects = []
        for r in windows:
            local = r.translated(-geo.topLeft())
            rect = (
                QRectF(local.x() / dpr, local.y() / dpr, local.width() / dpr, local.height() / dpr)
                .toAlignedRect()
                .intersected(self.rect())
            )
            if not rect.isEmpty():
                self.winrects.append(rect)
        self.edit = edit
        self.intent = "ocr"
        self.probe = None
        self.rect_sel = self.rect() if edit else QRect()
        self.ready = edit
        self.pressed = None
        self.mode = "矩形" if edit else ""
        self.edits = []
        self.pending = None
        self.cache = None
        self.setMouseTracking(True)
        self.setCursor(Qt.CrossCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.bar = QFrame(self)
        self.bar.setObjectName("bar")
        self.bar.setStyleSheet(
            "QFrame#bar{background:#ffffff;border-radius:10px;border:1px solid #cdd3e5;} QPushButton{padding:0 6px;font-size:13px;}"
        )
        tools = horizontal(self.bar, 2, 5)
        self.tool_buttons = {}
        for mode in ["矩形", "箭头", "高亮", "马赛克", "圆形", "序号", "画笔", "文字"]:
            t = btn(L(mode), fn=lambda m=mode: self.tool(m), h=32)
            t.setCheckable(True)
            t.setChecked(mode == self.mode)
            self.tool_buttons[mode] = t
            tools.addWidget(t)
        add(
            tools,
            btn(L("撤销"), fn=self.undo, tip="⌘Z" if desktop.MAC else "Ctrl+Z", h=32),
            btn("", "close", self.cancel, tip=L("取消 · Esc"), h=32),
            btn(
                L("保存"),
                "save",
                lambda: self.finish("save"),
                tip="⌘S" if desktop.MAC else "Ctrl+S",
                h=32,
            ),
            btn(L("贴图"), "pin", lambda: self.finish("pin"), tip=L("空格"), h=32),
            btn(
                L("复制"),
                "copy",
                lambda: self.finish("copy"),
                tip="⌘C" if desktop.MAC else "Ctrl+C",
                h=32,
            ),
            btn(L("识字"), "capture", lambda: self.finish("ocr"), "primary", L("回车识字"), 32),
        )
        self.ok = tools.itemAt(tools.count() - 1).widget()
        self.actions = btn(L("更多"), h=32)
        menu = QMenu(self.actions)
        for title, key in [
            (L("长截图 · 自动滚动"), "scroll"),
            (L("长截图 · 手动滚动"), "manual"),
            (L("录制 MP4"), "mp4"),
            (L("录制 GIF"), "gif"),
            (L("智能擦除与修图"), "erase"),
            (L("中英原位翻译"), "translate"),
        ]:
            if key == "scroll" and not desktop.WINDOWS:
                continue
            if key in ("manual", "scroll", "mp4", "gif") and desktop.wayland():
                continue
            menu.addAction(title, lambda checked=False, k=key: self.finish(k))
        self.actions.setMenu(menu)
        tools.insertWidget(9, self.actions)
        self.bar.adjustSize()
        if self.bar.width() > geo.width() - 6:
            for b in self.bar.findChildren(QPushButton):
                if b.text() in (L("保存"), L("贴图"), L("复制"), L("识字")):
                    b.setIcon(QIcon())
            self.bar.setStyleSheet(self.bar.styleSheet() + " QPushButton{padding:0 3px;font-size:12px;}")
            self.bar.adjustSize()
        self.bar.hide()
        if edit:
            self.position_bar()

    def set_intent(self, kind):
        self.intent = kind
        self.ok.setText(
            {
                "ocr": L("识字"),
                "scroll": L("长截图"),
                "manual": L("手动拼接"),
                "mp4": L("录制 MP4"),
                "gif": L("录制 GIF"),
                "erase": L("智能擦除"),
                "translate": L("翻译图片"),
            }.get(kind, L("识字"))
        )
        if kind.startswith("vl-"):
            self.ok.setText(L("视觉识别"))
        self.bar.adjustSize()
        if self.edit:
            self.position_bar()

    def tool(self, mode):
        self.mode = "" if mode == self.mode else mode
        for key, b in self.tool_buttons.items():
            b.setChecked(key == self.mode)

    def undo(self):
        if self.edits:
            self.edits.pop()
            self.cache = None
            self.update()

    def position_bar(self):
        self.bar.adjustSize()
        r = self.rect_sel
        x = max(3, min(self.width() - self.bar.width() - 3, r.right() - self.bar.width() + 1))
        y = r.bottom() + 9
        if y + self.bar.height() > self.height() - 4:
            y = r.top() - self.bar.height() - 9
            if y < 3:
                y = max(
                    2, min(self.height() - self.bar.height() - 4, r.bottom() - self.bar.height() - 4)
                )
        self.bar.move(x, y)
        self.bar.show()
        self.bar.raise_()

    def reset(self):
        self.tool("")
        self.rect_sel = QRect()
        self.edits = []
        self.cache = None
        self.bar.hide()
        self.ready = False
        self.pressed = None
        self.pending = None
        self.update()

    def cancel(self):
        self.done.emit("cancel", QImage())

    def sel_px(self):
        r = self.rect_sel
        return QRect(
            round(r.x() * self.dpr),
            round(r.y() * self.dpr),
            round(r.width() * self.dpr),
            round(r.height() * self.dpr),
        ).intersected(self.orig.rect())

    def cropped(self):
        if self.cache is None:
            self.cache = draw_marks(self.orig.copy(self.sel_px()), self.edits, self.dpr)
        return self.cache

    def finish(self, action):
        if self.ready and not self.rect_sel.isEmpty():
            self.done.emit(self.intent if action == "ocr" else action, self.cropped().copy())

    def window_at(self, p):
        return next((r for r in self.winrects if r.contains(p)), QRect())

    def mousePressEvent(self, e):
        if e.button() == Qt.RightButton:
            if self.ready and not self.edit:
                self.reset()
            else:
                self.cancel()
            return
        if e.button() != Qt.LeftButton:
            return
        pos = e.position().toPoint()
        if self.ready and self.mode and self.rect_sel.contains(pos):
            self.pressed = pos
            self.bar.hide()
            local = pos - self.rect_sel.topLeft()
            if self.mode == "文字":
                self.pressed = None
                s, ok = QInputDialog.getText(self, L("标注文字"), L("标注内容"))
                if ok and s.strip():
                    self.edits.append(("文字", local, local, s[:200]))
                    self.cache = None
                    self.update()
                self.position_bar()
                return
            if self.mode == "画笔":
                self.pending = (self.mode, local, local, [local])
            if self.mode == "序号":
                self.pending = (self.mode, pos - self.rect_sel.topLeft(), pos - self.rect_sel.topLeft())
            return
        self.reset()
        self.pressed = pos
        self.rect_sel = QRect(pos, pos)

    def mouseMoveEvent(self, e):
        pos = e.position().toPoint()
        self.probe = pos
        if self.pressed is not None:
            if self.mode and self.ready:
                p0 = self.rect_sel.topLeft()
                bounded = QPoint(
                    max(0, min(pos.x() - p0.x(), self.rect_sel.width() - 1)),
                    max(0, min(pos.y() - p0.y(), self.rect_sel.height() - 1)),
                )
                if self.mode == "画笔":
                    if self.pending and len(self.pending[3]) < 6000:
                        self.pending[3].append(bounded)
                else:
                    self.pending = (self.mode, self.pressed - p0, bounded)
            else:
                self.rect_sel = inclusive_rect(self.pressed, pos).intersected(self.rect())
        elif not self.ready:
            self.rect_sel = self.window_at(pos)
        self.update()

    def mouseReleaseEvent(self, e):
        if self.pressed is None or e.button() != Qt.LeftButton:
            return
        if self.ready and self.mode:
            if self.pending:
                self.edits.append(self.pending)
                self.pending = None
                self.cache = None
        else:
            self.rect_sel = inclusive_rect(self.pressed, e.position().toPoint()).intersected(self.rect())
            if self.rect_sel.width() < 4 or self.rect_sel.height() < 4:
                self.rect_sel = self.window_at(self.pressed)
            self.ready = not self.rect_sel.isEmpty()
        self.pressed = None
        if self.ready:
            self.position_bar()
        self.update()

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton and self.ready:
            self.finish("ocr")

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.cancel()
        elif e.key() == Qt.Key_C and not e.modifiers() and self.probe is not None:
            point = self.pixel_at()
            if self.orig.rect().contains(point):
                QApplication.clipboard().setText(self.orig.pixelColor(point).name().upper())
                self.done.emit("color", QImage())
        elif e.matches(QKeySequence.Undo):
            self.undo()
        elif e.matches(QKeySequence.Copy):
            self.finish("copy")
        elif e.matches(QKeySequence.Save):
            self.finish("save")
        elif e.matches(QKeySequence.SelectAll):
            self.reset()
            self.rect_sel = self.rect()
            self.ready = True
            self.position_bar()
            self.update()
        elif e.key() in [Qt.Key_Return, Qt.Key_Enter]:
            self.finish("ocr")
        elif e.key() == Qt.Key_Space:
            self.finish("pin")

    def pixel_at(self):
        return QPoint(int(self.probe.x() * self.dpr), int(self.probe.y() * self.dpr))

    def magnify(self, p):
        if self.probe is None or self.ready or not self.orig.rect().contains(self.pixel_at()):
            return
        center = self.pixel_at()
        x = self.probe.x() + 23
        y = self.probe.y() + 20
        if x + 145 > self.width():
            x = self.probe.x() - 164
        if y + 134 > self.height():
            y = self.probe.y() - 157
        box = QRect(x, y, 142, 130)
        p.save()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#20283f"))
        p.drawRoundedRect(box, 8, 8)
        p.setRenderHint(QPainter.SmoothPixmapTransform, False)
        p.drawImage(
            QRect(x + 5, y + 5, 132, 90), self.orig, QRect(center.x() - 9, center.y() - 6, 19, 13)
        )
        p.setPen(QPen(QColor("#7166ff"), 1))
        p.drawLine(x + 71, y + 5, x + 71, y + 95)
        p.drawLine(x + 5, y + 50, x + 137, y + 50)
        p.setPen(QPen(Qt.white, 1))
        p.setBrush(Qt.NoBrush)
        p.drawRect(x + 67, y + 46, 8, 8)
        color = self.orig.pixelColor(center)
        p.fillRect(x + 9, y + 105, 15, 15, color)
        p.setFont(font(12, True))
        p.drawText(QRect(x + 29, y + 96, 114, 31), Qt.AlignCenter, color.name().upper() + L("   C 取色"))
        p.restore()

    def paintEvent(self, e):
        p = QPainter(self)
        p.drawImage(self.rect(), self.orig)
        p.fillRect(self.rect(), QColor(9, 15, 36, 116))
        r = self.rect_sel
        if not r.isEmpty():
            if self.ready:
                img = self.cropped()
                if self.pending:
                    img = draw_marks(img, [self.pending], self.dpr)
                p.drawImage(r, img)
            else:
                p.drawImage(r, self.orig, self.sel_px())
            p.setPen(QPen(QColor("#6b62ff"), 2))
            p.drawRect(r.adjusted(0, 0, -1, -1))
            for v in [r.topLeft(), r.topRight(), r.bottomLeft(), r.bottomRight()]:
                p.fillRect(v.x() - 3, v.y() - 3, 7, 7, QColor("#fdfdff"))
            if not self.edit:
                box = self.sel_px()
                msg = f"{box.width()} × {box.height()}"
                p.setFont(font(12, True))
                tag = QRect(max(1, min(self.width() - 118, r.left())), max(2, r.top() - 29), 115, 25)
                p.fillRect(tag, QColor("#272847"))
                p.setPen(Qt.white)
                p.drawText(tag, Qt.AlignCenter, msg)
        if not self.ready and self.pressed is None:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(24, 29, 52, 232))
            p.setRenderHint(QPainter.Antialiasing)
            box = QRect(self.width() // 2 - 216, 23, 432, 42)
            p.drawRoundedRect(box, 12, 12)
            p.setPen(Qt.white)
            p.setFont(font(14))
            p.drawText(
                box,
                Qt.AlignCenter,
                L("拖动框选  ·  单击窗口  ·  Ctrl+A 全屏  ·  Esc 取消")
                if desktop.WINDOWS
                else L("拖动框选  ·  Ctrl+A 全屏  ·  Esc 取消"),
            )
        self.magnify(p)
        p.end()
