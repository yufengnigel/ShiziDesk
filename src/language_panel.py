"""Interface language and OCR models are separate user preferences."""

import threading
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QComboBox, QWidget

from languages import L, LOCALES, language
import ocr_languages as ocr
from ui import txt, btn, vertical, horizontal, add, GRAY


class Download(QThread):
    result = Signal(str)

    def __init__(self, code, parent):
        super().__init__(parent)
        self.code = code
        self.stop = threading.Event()

    def run(self):
        try:
            ocr.download(self.code, self.stop)
        except Exception as exc:
            self.result.emit(str(exc)[:160])


class LanguagePanel(QWidget):
    def __init__(self, window):
        super().__init__()
        self.worker = None
        self.ui = QComboBox()
        self.ui.setObjectName("interfaceLanguage")
        self.ocr = QComboBox()
        self.ocr.setObjectName("ocrLanguage")
        for code, title in LOCALES.items():
            self.ui.addItem(title, code)
        for code in ocr.LANGUAGES:
            self.ocr.addItem(ocr.label(code), code)
        for menu, current in ((self.ui, language()), (self.ocr, ocr.ACTIVE)):
            menu.setCurrentIndex(menu.findData(current))
            menu.setMinimumWidth(172)
            menu.view().setMinimumWidth(210)
        self.install = btn(L("下载模型"), "save", self.fetch, "soft", h=30)
        self.info = txt("", 12, GRAY)
        self.info.setWordWrap(True)
        col = vertical(self, 6)
        add(
            col,
            add(horizontal(), txt(L("界面语言")), 0, self.ui),
            add(horizontal(), txt(L("识别语言")), 0, self.install, self.ocr),
            self.info,
        )
        self.ocr.currentIndexChanged.connect(self.refresh)
        self.ui.setAccessibleName(L("界面语言"))
        self.ocr.setAccessibleName(L("识别语言"))
        self.refresh()
        if window.job or window.extra or window.api or window.session or window.capturing:
            self.setEnabled(False)
            self.info.setText(L("请等待当前任务结束。"))

    def refresh(self):
        key = self.ocr.currentData()
        available = ocr.ready(key)
        self.install.setVisible(not available)
        if available:
            self.info.setText(L("更改识别语言后，新任务和重新识别会使用新模型。"))
        else:
            spec = ocr.pack(key)
            self.info.setText(
                L("从 ModelScope 下载 {0} MB，只下载模型，不发送图片。", round(spec["bytes"] / 1e6, 1))
            )

    def fetch(self):
        if self.worker:
            self.worker.stop.set()
            return
        self.info.setText(L("正在下载并校验模型…"))
        self.install.setText(L("取消"))
        self.ocr.setEnabled(False)
        self.error = ""
        self.worker = Download(self.ocr.currentData(), self)
        self.worker.result.connect(self.failed)
        self.worker.finished.connect(self.finished)
        self.worker.start()

    def failed(self, message):
        self.error = message

    def finished(self):
        self.worker.deleteLater()
        self.worker = None
        self.install.setText(L("下载模型"))
        self.ocr.setEnabled(True)
        self.refresh()
        if self.error:
            self.info.setText(self.error)

    def valid(self):
        if self.worker:
            return False
        if not ocr.ready(self.ocr.currentData()):
            self.info.setText(L("请先安装并校验识别模型 · {0}", self.ocr.currentText()))
            return False
        return True
