from languages import L
from PySide6.QtCore import QPoint, QPointF, QRectF, Signal
from PySide6.QtGui import QColor, QCursor, QImage, QKeySequence, QPainter, QPen, Qt
from PySide6.QtWidgets import QApplication, QLabel, QMenu, QSizeGrip, QSizePolicy, QSlider, QWidget
from ui import add, btn, font, horizontal, vertical
import unicodedata


class Canvas(QWidget):
    notice = Signal(str)
    scaleChanged = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMouseTracking(True)
        self.setMinimumSize(80, 80)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.menu)
        self.im = QImage()
        self.boxes = []
        self.chars = []
        self.zoom = 1.0
        self.pan = QPointF()
        self.drag = None
        self.anchor = None
        self.end = None
        self.hover = -1
        self.show_boxes = False
        self.margin = 18
        self.dot = True
        self.pin = False

    def load(self, im, boxes):
        self.im = im
        self.boxes = boxes or []
        self.chars = []
        self.spans = []
        for n, b in enumerate(self.boxes):
            x, y, r, d, s = b[:5]
            weights = [1 if unicodedata.east_asian_width(c) in ("W", "F") else 0.56 for c in s]
            total = max(0.5, sum(weights))
            px = x
            start = len(self.chars)
            for c, wt in zip(s, weights):
                length = (r - x) * wt / total
                self.chars.append((c, QRectF(px, y, length, d - y), n, b[6]))
                px += length
            self.spans.append((start, len(self.chars)))
        self.fit()

    def fit(self):
        self.zoom = 1.0
        self.pan = QPointF()
        self.drag = None
        self.hover = -1
        self.anchor = self.end = None
        self.update()
        self.scaleChanged.emit(self.scale_text())

    def factor(self):
        return (
            max(
                0.005,
                min(
                    (self.width() - 2 * self.margin) / max(1, self.im.width()),
                    (self.height() - 2 * self.margin) / max(1, self.im.height()),
                ),
            )
            * self.zoom
        )

    def scale_text(self):
        return f"{round(self.factor() * 100)}%"

    def offset(self):
        k = self.factor()
        return (
            QPointF((self.width() - k * self.im.width()) / 2, (self.height() - k * self.im.height()) / 2)
            + self.pan
        )

    def at(self, pt):
        return (QPointF(pt) - self.offset()) / self.factor()

    def move_zoom(self, mult, pt=None):
        pt = pt or QPointF(self.width() / 2, self.height() / 2)
        prev = self.at(pt)
        self.zoom = min(36, max(0.25, self.zoom * mult))
        self.pan += pt - self.offset() - prev * self.factor()
        self.update()
        self.scaleChanged.emit(self.scale_text())

    def wheelEvent(self, e):
        self.move_zoom(1.18 if e.angleDelta().y > 0 else 1 / 1.18, e.position())

    def resizeEvent(self, e):
        self.scaleChanged.emit(self.scale_text())

    def hit(self, p, closest=False):
        best = 1e20
        n = -1
        for i, b in enumerate(self.boxes):
            dx = max(b[0] - p.x(), p.x() - b[2], 0)
            dy = max(b[1] - p.y(), p.y() - b[3], 0)
            if not closest and (dx > 2 or dy > 2):
                continue
            dist = dx * dx + dy * dy * 9
            if dist < best:
                best = dist
                n = i
        if n < 0:
            return None
        a, z = self.spans[n]
        return min(range(a, z), key=lambda i: abs(self.chars[i][1].center().x() - p.x()), default=None)

    def mousePressEvent(self, e):
        if e.button() not in (Qt.LeftButton, Qt.MiddleButton):
            return
        self.setFocus()
        i = (
            self.hit(self.at(e.position()))
            if e.button() == Qt.LeftButton and not e.modifiers() & Qt.AltModifier
            else None
        )
        self.anchor = self.end = i
        if i is None:
            self.drag = e.globalPosition() if self.pin else e.position()
            self.setCursor(Qt.ClosedHandCursor)
        self.update()

    def mouseMoveEvent(self, e):
        if self.drag is not None:
            pos = e.globalPosition() if self.pin else e.position()
            delta = pos - self.drag
            if self.pin:
                self.window().move(self.window().pos() + delta.toPoint())
            else:
                self.pan += delta
            self.drag = pos
        elif self.anchor is not None and e.buttons() & Qt.LeftButton:
            self.end = self.hit(self.at(e.position()), True)
        else:
            i = self.hit(self.at(e.position()))
            self.hover = -1 if i is None else self.chars[i][2]
            self.setCursor(Qt.IBeamCursor if i is not None else Qt.OpenHandCursor)
        self.update()

    def mouseReleaseEvent(self, e):
        if self.drag is not None:
            self.drag = None
            self.setCursor(Qt.OpenHandCursor)
        if self.selected():
            self.notice.emit(L("已选中图片文字，按 Ctrl+C 复制"))

    def mouseDoubleClickEvent(self, e):
        i = self.hit(self.at(e.position()))
        if i is not None:
            self.anchor, z = self.spans[self.chars[i][2]]
            self.end = z - 1
            self.update()
        else:
            self.fit()

    def leaveEvent(self, e):
        self.hover = -1
        self.update()

    def selected(self):
        if self.anchor is None or self.end is None:
            return ""
        a, z = sorted((self.anchor, self.end))
        prev = None
        out = ""
        for c, _, block, row in self.chars[a : z + 1]:
            if prev and prev[0] != block:
                out += "\n" if prev[1] != row else "  "
            out += c
            prev = (block, row)
        return out

    def copy(self):
        if self.selected():
            QApplication.clipboard().setText(self.selected())
            self.notice.emit(L("已复制选中的文字"))
        else:
            QApplication.clipboard().setImage(self.im)
            self.notice.emit(L("已复制原图"))

    def keyPressEvent(self, e):
        if e.matches(QKeySequence.Copy):
            self.copy()
        elif e.matches(QKeySequence.SelectAll) and self.chars:
            self.anchor = 0
            self.end = len(self.chars) - 1
            self.update()
        elif e.key() == Qt.Key_Escape and self.anchor is not None:
            self.anchor = self.end = None
            self.update()
        else:
            super().keyPressEvent(e)

    def menu(self, pos):
        m = QMenu(self)
        if self.selected():
            m.addAction(L("复制所选文字"), self.copy)
        m.addAction(L("复制图片"), lambda: QApplication.clipboard().setImage(self.im))
        m.addAction(L("适应窗口"), self.fit)
        if self.pin:
            m.addAction(L("关闭贴图"), self.window().close)
        m.exec(self.mapToGlobal(pos))

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#F4F6FB"))
        if self.dot:
            p.setPen(QColor("#D9DEEF"))
            for x in range(8, self.width(), 16):
                p.drawPoints([QPoint(x, y) for y in range(8, self.height(), 16)])
        if self.im.isNull():
            return
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.translate(self.offset())
        k = self.factor()
        p.scale(k, k)
        p.fillRect(QRectF(self.im.rect()).adjusted(-1 / k, -1 / k, 1 / k, 2 / k), QColor("#dce0eb"))
        p.drawImage(0, 0, self.im)
        if self.show_boxes or self.hover != -1:
            for i, b in enumerate(self.boxes):
                if self.show_boxes or i == self.hover:
                    low = len(b) > 5 and b[5] < 0.88
                    color = QColor("#f58520" if low else "#5549e5")
                    color.setAlpha(42 if low else 30 if i == self.hover else 17)
                    r = QRectF(b[0], b[1], b[2] - b[0], b[3] - b[1])
                    p.fillRect(r, color)
                    p.setPen(QPen(QColor("#ed7e20" if low else "#847df0"), 1 / k))
                    p.drawLine(r.bottomLeft(), r.bottomRight())
        if self.anchor is not None and self.end is not None:
            a, z = sorted((self.anchor, self.end))
            for c, r, n, row in self.chars[a : z + 1]:
                p.fillRect(r, QColor(84, 82, 245, 86))
        p.end()


class Grip(QLabel):
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.window().windowHandle().startSystemMove()


class Pin(QWidget):
    def __init__(self, im, boxes):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setWindowTitle(L("映字舟 · 贴图"))
        self.setStyleSheet("Pin{background:white;border:1px solid #b2b5ee;}")
        self.view = Canvas()
        self.view.pin = True
        self.view.dot = False
        self.view.margin = 0
        self.view.load(im, boxes)
        col = vertical(self, 0, 1)
        bar = horizontal(None, 2, (8, 0, 3, 0))
        self.tip = Grip(L("映字舟   ·   拖动此处移动"))
        self.tip.setFont(font(11))
        self.tip.setCursor(Qt.SizeAllCursor)
        self.tip.setStyleSheet("color:#5d6780")
        self.tip.setMinimumWidth(40)
        self.tip.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        bar.addWidget(self.tip, 1)
        self.fade = QSlider(Qt.Horizontal)
        self.fade.setRange(25, 100)
        self.fade.setValue(100)
        self.fade.setFixedWidth(60)
        self.fade.setToolTip(L("透明度"))
        self.fade.valueChanged.connect(lambda v: self.setWindowOpacity(v / 100))
        add(
            bar,
            self.fade,
            btn("", "fit", self.view.fit, tip=L("恢复缩放"), h=30),
            btn("", "copy", self.view.copy, tip=L("复制选中文字或原图"), h=30),
            btn("", "close", self.close, tip=L("关闭贴图"), h=30),
        )
        col.addLayout(bar)
        col.addWidget(self.view, 1)
        self.grip = QSizeGrip(self)
        self.setMinimumSize(230, 105)
        self.view.notice.connect(
            lambda t: self.tip.setText(L("已复制") if L("已复制") in t else L("Ctrl+C 复制选区"))
        )
        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        area = screen.availableGeometry()
        k = min(1, area.width() * 0.55 / im.width(), area.height() * 0.6 / im.height())
        self.resize(max(275, int(im.width() * k) + 2), max(155, int(im.height() * k) + 32))
        self.move(area.center() - self.rect().center())

    def resizeEvent(self, e):
        self.grip.move(self.width() - self.grip.width(), self.height() - self.grip.height())

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(e)
