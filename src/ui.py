from PySide6.QtCore import QSettings, QSize
from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QImage, QPainter, QPalette, QPixmap, Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLayout, QPushButton, QVBoxLayout
from PySide6.QtSvg import QSvgRenderer
from PIL import Image

BLUE = "#5549E5"
INK = "#19253D"
GRAY = "#67728A"
LINE = "#E3E7F1"
ICONS = {
    "video": "M4 5H14Q16 5 16 7V17Q16 19 14 19H4Q2 19 2 17V7Q2 5 4 5 M16 10L22 6V18L16 14",
    "flow": "M3 3H10V10H3ZM14 14H21V21H14Z M14 6H18V10 M6 14V18H10",
    "server": "M3 4H21V10H3Z M3 14H21V20H3Z M6 7H8M6 17H8",
    "eraser": "M4 11L13 2L22 11L12 21H8L2 15Z M7 9L16 17M12 21H22",
    "language": "M2 5H14M8 2V5M4 9L11 16M12 5Q10 14 3 17M12 21L17 9L22 21M14 17H20",
    "stack": "M12 2L22 7L12 12L2 7Z M2 12L12 17L22 12M2 17L12 22L22 17",
    "long": "M5 7V3H19V7M5 17V21H19V17 M12 7V16M8 12L12 16L16 12",
    "capture": "M8 3H5Q3 3 3 5V8 M16 3H19Q21 3 21 5V8 M3 16V19Q3 21 5 21H8 M16 21H19Q21 21 21 19V16 M8 9H16V15H8Z",
    "file": "M3 7V5Q3 4 5 4H10L13 7H20Q21 7 21 9V18Q21 20 19 20H5Q3 20 3 18Z M4 10H21",
    "paste": "M9 5H6Q4 5 4 7V19Q4 21 6 21H18Q20 21 20 19V7Q20 5 18 5H15 M9 3H15V7H9Z M8 12H16 M8 16H13",
    "copy": "M9 8H19Q21 8 21 10V19Q21 21 19 21H10Q8 21 8 19V10Q8 8 9 8 M15 5V4Q15 3 13 3H5Q3 3 3 5V13Q3 15 5 15H5",
    "send": "M12 15V3M7 8L12 3L17 8M4 13V19Q4 21 6 21H18Q20 21 20 19V13",
    "save": "M12 3V15M7 10L12 15L17 10M4 14V19Q4 21 6 21H18Q20 21 20 19V14",
    "pin": "M15 3L21 9L17 10L13 15L12 20L4 12L9 11L14 6Z M8 16L3 21",
    "plus": "M5 12H19M12 5V19",
    "minus": "M5 12H19",
    "fit": "M3 9V4H9 M15 4H21V9 M3 15V20H9 M15 20H21V15 M8 8H16V16H8Z",
    "close": "M6 6L18 18M6 18L18 6",
    "next": "M9 6L15 12L9 18",
    "down": "M6 9L12 15L18 9",
    "plain": "M5 4H19M5 9H19M5 14H19M5 19H14",
    "table": "M3 4H21V20H3Z M3 10H21 M3 15H21 M10 10V20",
    "ai": "M11 3C10 10 9 11 2 12C9 13 10 14 11 21C12 14 13 13 20 12C13 11 12 10 11 3Z M19 2V8M16 5H22",
    "up": "M12 16V3 M6 9L12 3L18 9 M4 16V20H20V16",
    "image": "M3 4H21V20H3Z M3 16L8 11L13 16L17 12L21 16 M16 8A1 1 0 1 1 14 8A1 1 0 1 1 16 8",
    "settings": "M3 6H12M17 6H21M3 12H6M11 12H21M3 18H13M18 18H21M12 4H16V8H12Z M7 10H11V14H7Z M14 16H18V20H14Z",
    "check": "M4 12L9 17L20 6",
    "local": "M12 2L20 5V11Q20 18 12 22Q4 18 4 11V5Z M8 12L11 15L16 9",
    "trash": "M3 6H21M9 6V3H15V6M6 7L7 21H17L18 7M10 10V17M14 10V17",
    "refresh": "M20 11A8 8 0 1 0 18 18M20 4V11H13",
    "history": "M3 11A9 9 0 1 1 5 18M3 5V11H9M12 7V12L16 14",
    "doc": "M6 3H14L19 8V21H5V3Z M14 3V8H19 M8 12H16 M8 16H14",
    "brush": "M14 5L19 10M4 20L5 15L17 3L21 7L9 19Z",
    "rotate": "M6 9H15V19H5V9M11 3Q21 3 21 13M17 10L21 14L24 9",
    "right": "M4 12H20 M14 6L20 12L14 18",
    "stop": "M5 5H19V19H5Z",
    "qr": "M3 3H9V9H3Z M15 3H21V9H15Z M3 15H9V21H3Z M15 15H17V17H21V21H15Z",
}


def svg(s, size):
    p = QPixmap(size * 2, size * 2)
    p.fill(Qt.transparent)
    qp = QPainter(p)
    QSvgRenderer(s.encode()).render(qp)
    qp.end()
    p.setDevicePixelRatio(2)
    return p


def icon(key, col=GRAY, size=18):
    return QIcon(
        svg(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path stroke="{col}" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" fill="none" d="{ICONS[key]}"/></svg>',
            size,
        )
    )


def logo(size=36):
    return svg(
        """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
    <defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#8472ff"/><stop offset="1" stop-color="#4435d1"/></linearGradient></defs>
    <rect x="1" y="1" width="62" height="62" rx="17" fill="url(#g)"/>
    <path d="M26 14H19Q14 14 14 19V26M38 14H45Q50 14 50 19V26M14 38V45Q14 50 19 50H26M38 50H45Q50 50 50 45V38" stroke="white" stroke-linecap="round" stroke-width="4" fill="none"/>
    <path d="M22 24H42 M32 24V41M27 41H37" stroke="white" stroke-linecap="round" stroke-width="4.5"/>
    <path d="M19 33H45" stroke="#9ff9da" stroke-linecap="round" stroke-width="3.4"/></svg>""",
        size,
    )


def font(sz=14, bold=False):
    from languages import language

    family = {
        "ja": "Yu Gothic UI",
        "ko": "Malgun Gothic",
        "zh": "Microsoft YaHei UI",
        "zh-Hant": "Microsoft JhengHei UI",
    }.get(language(), "Segoe UI")
    f = QFont()
    f.setFamilies(
        list(
            dict.fromkeys(
                (
                    family,
                    "Segoe UI",
                    "Microsoft YaHei UI",
                    "Yu Gothic",
                    "Malgun Gothic",
                    "Segoe UI Symbol",
                )
            )
        )
    )
    f.setPixelSize(sz)
    f.setWeight(QFont.DemiBold if bold else QFont.Normal)
    return f


def txt(s="", size=14, col=INK, bold=False):
    v = QLabel(s)
    v.setTextFormat(Qt.PlainText)
    v.setFont(font(size, bold))
    v.setStyleSheet(f"color:{col}; background:transparent;")
    return v


def btn(s, key=None, fn=None, role="flat", tip="", h=36):
    b = QPushButton(s)
    b.setCursor(Qt.PointingHandCursor)
    b.setProperty("role", role)
    b.setFont(font(13, role in ("primary", "soft")))
    if key:
        b.setIcon(icon(key, "white" if role == "primary" else BLUE if role == "soft" else "#45526c"))
    if not s:
        b.setFixedWidth(h)
    b.setFixedHeight(h)
    b.setIconSize(QSize(17, 17))
    if fn:
        b.clicked.connect(lambda checked=False: fn())
    if tip:
        b.setToolTip(tip)
    return b


def horizontal(parent=None, space=8, margin=0):
    a = QHBoxLayout(parent)
    a.setSpacing(space)
    a.setContentsMargins(*([margin] * 4 if isinstance(margin, int) else margin))
    return a


def vertical(parent=None, space=8, margin=0):
    a = QVBoxLayout(parent)
    a.setSpacing(space)
    a.setContentsMargins(*([margin] * 4 if isinstance(margin, int) else margin))
    return a


def add(layout, *items):
    for w in items:
        if isinstance(w, int):
            if w:
                layout.addSpacing(w)
            else:
                layout.addStretch(1)
        elif isinstance(w, QLayout):
            layout.addLayout(w)
        else:
            layout.addWidget(w)
    return layout


def panel(bg="white", border="transparent", r=12):
    f = QFrame()
    f.setObjectName("panel")
    f.setStyleSheet(f"QFrame#panel{{background:{bg};border:1px solid {border};border-radius:{r}px}}")
    return f


def line():
    divider = QFrame()
    divider.setFixedHeight(1)
    divider.setStyleSheet("background:#e8ebf3;")
    return divider


def qimage(im):
    im = im.convert("RGB")
    return QImage(im.tobytes(), im.width, im.height, im.width * 3, QImage.Format_RGB888).copy()


def pil(im):
    a = im.convertToFormat(QImage.Format_RGB888)
    return Image.frombytes(
        "RGB", (a.width(), a.height()), bytes(a.constBits()), "raw", "RGB", a.bytesPerLine(), 1
    )


def settings():
    return QSettings("ShiziDesk", "ShiziOCR2-OSS")


CSS = """
QMainWindow, QDialog {background:#f6f7fb;}
QToolTip {background:#1f2840;color:white;padding:6px;border:0px;}
QPushButton{background:transparent;border:1px solid transparent;color:#394962;border-radius:8px;padding:0 9px;}
QPushButton[role="line"]{background:white;border-color:#dee3ef;}
QPushButton:hover{background:#eceefd;color:#5044d9;}
QPushButton[role="primary"]{background:#5549e5;color:white;border-color:#5549e5;padding:0px 15px;}
QPushButton[role="primary"]:hover{background:#483ace;}
QPushButton[role="soft"], QPushButton:checked{background:#eceafe;color:#5044d9;}
QPushButton[role="soft"]:hover{background:#dfdcfe;}
QPushButton:pressed{background:#d8ddfa;}
QPushButton:disabled{background:#f1f3f8;color:#98a1b6;border:0px;}
QPushButton:focus{border-color:#8f91f2;}
QPushButton:!focus{outline:none;}
QPushButton::menu-indicator{image:none;width:0px;}
QLineEdit,QComboBox,QSpinBox,QKeySequenceEdit{background:white;color:#18223d;border:1px solid #dce1ee;border-radius:7px;padding:7px;}
QLineEdit:focus,QComboBox:focus,QKeySequenceEdit:focus{border:1px solid #766cf1;}
QPlainTextEdit,QTextEdit{border:none;background:white;color:#1c2945;selection-background-color:#d6d5ff;selection-color:#232861;}
QListWidget{background:transparent;border:none;outline:none;}
QListWidget::item{border-radius:9px;margin:1px 0;padding:1px;}
QListWidget::item:selected{background:#ecebfd;}
QListWidget::item:hover:!selected{background:#f1f3f8;}
QMenu{background:white;border:1px solid #e0e4f0;border-radius:8px;padding:6px;color:#273654;}
QMenu::item{padding:8px 20px 8px 12px;border-radius:5px;}
QMenu::item:selected{background:#ebeaff;color:#5245e0;}
QMenu::item:disabled{color:#9ca4b2;}
QMenu::separator{height:1px;background:#ebedf5;margin:4px;}
QTableWidget{border:0;gridline-color:#e2e7f3;background:white;alternate-background-color:#f7f9fe;selection-background-color:#d9dcfa;selection-color:#27316f;color:#19253d;}
QHeaderView::section{background:#f0f2fb;border:0;border-right:1px solid #e5e9f3;border-bottom:1px solid #e5e9f3;color:#606c87;padding:5px;}
QScrollBar:vertical{background:transparent;width:9px;margin:0;}
QScrollBar::handle:vertical{background:#d4d9e9;border-radius:4px;min-height:26px;}
QScrollBar:horizontal{height:9px;background:transparent;margin:0;}
QScrollBar::handle:horizontal{background:#d4d9e9;border-radius:4px;min-width:26px;}
QScrollBar::add-line,QScrollBar::sub-line{width:0;height:0;}
QSplitter::handle{background:transparent;}
QProgressBar{border:none;background:#e7e9fd;border-radius:2px;}
QProgressBar::chunk{background:#6359f1;border-radius:2px;}
QCheckBox{color:#35445b;spacing:7px;}
"""


def init_style(app):
    if app.platformName() == "offscreen" and not app.property("testFontsReady"):
        import os

        app.setProperty("testFontsReady", True)
        for file in (
            "msyh.ttc",
            "msyhbd.ttc",
            "msjh.ttc",
            "msjhbd.ttc",
            "malgun.ttf",
            "malgunbd.ttf",
            "YuGothM.ttc",
            "YuGothB.ttc",
            "segoeui.ttf",
            "segoeuib.ttf",
            "seguisym.ttf",
        ):
            QFontDatabase.addApplicationFont(os.path.join(os.environ["windir"], "Fonts", file))
    if app.style().objectName().lower() != "fusion":
        app.setStyle("Fusion")
    app.setFont(font())
    pal = app.palette()
    for k, v in [
        (QPalette.Window, "#f6f7fb"),
        (QPalette.Base, "white"),
        (QPalette.Button, "white"),
        (QPalette.WindowText, INK),
        (QPalette.Text, INK),
        (QPalette.ButtonText, INK),
        (QPalette.Highlight, BLUE),
        (QPalette.HighlightedText, "white"),
        (QPalette.PlaceholderText, "#939db4"),
    ]:
        pal.setColor(k, QColor(v))
    app.setPalette(pal)
    app.setStyleSheet(CSS)
    app.setWindowIcon(QIcon(logo(64)))
