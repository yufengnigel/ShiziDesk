"""映字舟 OCR.  Desktop entry point."""

from languages import L
import languages
import ocr_languages as ocr
from PySide6.QtCore import QLocale

import sys
import os
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core
from PySide6.QtCore import (
    QAbstractNativeEventFilter,
    QDate,
    QDateTime,
    QEvent,
    QRect,
    QSize,
    QTime,
    QTimer,
)
from PySide6.QtGui import QCursor, QIcon, QImage, QKeySequence, QShortcut, QTransform, Qt
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QSizePolicy,
    QStackedWidget,
    QSystemTrayIcon,
    QWidget,
)
from ui import (
    BLUE,
    GRAY,
    INK,
    LINE,
    add,
    btn,
    horizontal,
    icon,
    init_style,
    line,
    logo,
    panel,
    pil,
    qimage,
    settings,
    txt,
    vertical,
)
from jobs import Item, Queue, TextAssist
from workspace import Start, TaskRow, Desk
from capture import Capture, window_rects
from dialogs import Preferences, PdfPages
from view import Pin
from controller import Features, show_panel
import intelligence as ai
from tools_ui import FieldDialog
from PySide6.QtNetwork import QLocalServer, QLocalSocket
import desktop
import ctypes
from ctypes import wintypes as wt


class Hotkey(QAbstractNativeEventFilter):
    def __init__(self, w):
        super().__init__()
        self.w = w
        self.local = None
        self.code = 0x3742
        self.registered = False
        self.last_error = 0

    def release(self):
        if self.local is not None:
            self.local.setEnabled(False)
            self.local.deleteLater()
            self.local = None
        elif self.registered:
            ctypes.windll.user32.UnregisterHotKey(None, self.code)
            self.registered = False

    def bind(self, name):
        self.release()
        self.last_error = 0
        if name == "关闭":
            return True
        if not desktop.WINDOWS:
            self.local = QShortcut(QKeySequence(name), self.w)
            self.local.setAutoRepeat(False)
            self.local.activated.connect(self.w.capture)
            return True
        mods = 0x4000
        if "Ctrl+" in name:
            mods |= 2
        if "Alt+" in name:
            mods |= 1
        if "Shift+" in name:
            mods |= 4
        key = name.split("+")[-1]
        vk = 0x6F + int(key[1:]) if len(key) > 1 else ord(key)
        user = ctypes.WinDLL("user32", use_last_error=True)
        self.registered = bool(user.RegisterHotKey(None, self.code, mods, vk))
        if not self.registered:
            self.last_error = ctypes.get_last_error()
        return self.registered

    def nativeEventFilter(self, kind, msg):
        if bytes(kind) in (b"windows_generic_MSG", b"windows_dispatcher_MSG"):
            x = wt.MSG.from_address(int(msg))
            if x.message == 0x312 and x.wParam == self.code:
                QTimer.singleShot(0, self.w.capture)
                return True, 0
        return False, 0


class Window(Features, QMainWindow):
    def __init__(self, test=False):
        super().__init__()
        self.test = test
        self.init_features()
        self.setMinimumSize(928, 620)
        self.resize(1150, 740)
        self.setAcceptDrops(True)
        s = settings()
        default_hot = "Ctrl+Alt+X" if desktop.WINDOWS else "F6"
        self.hot = s.value("hot", default_hot) if not test else default_hot
        self.clip = s.value("clip", False, type=bool) if not test else False
        self.to_tray = s.value("to_tray", False, type=bool) if not test else False
        self.model = s.value("model", "") if not test else ""
        self.url = s.value("url", "") if not test else ""
        self.token = ""
        self.pins = []
        self.covers = []
        self.items = []
        self.rows = {}
        self.job = None
        self.api = None
        self.capturing = False
        self.vision_next = ""
        self.fields = L("报价编号，日期，交货期，合计")
        self.dialog_active = False
        self.quit_soon = False
        self.was_visible = True
        self.copy_next = False
        self.pin_next = False
        self.wait_pin = None
        self.hotkey = Hotkey(self)
        self.tray = None
        self.build_surface()
        self.current = []
        self.update_state()
        self.say(L("会话仅在本次运行中保留，退出前请导出需要的结果。"))
        self.update_hot()
        self.bind_actions(test)

    def build_surface(self):
        self.setWindowTitle(L("映字舟 OCR 2.3.1"))
        shell = QWidget()
        self.setCentralWidget(shell)
        layout = horizontal(shell, 0, 0)
        rail = panel("white", LINE, 0)
        rail.setFixedWidth(224 if languages.language().startswith("zh") else 252)
        sidebar = vertical(rail, 7, (14, 19, 14, 12))
        mark = QLabel()
        mark.setPixmap(logo(37))
        brand = add(
            horizontal(None, 8, (5, 0, 0, 0)),
            mark,
            txt(L("映字舟"), 21 if languages.language().startswith("zh") else 18, INK, True),
            txt("OCR  2.3.1", 12, BLUE, True),
            0,
        )
        self.shot = btn(L("  截图识别"), "capture", self.capture, "primary", h=44)
        if desktop.wayland():
            self.shot.setText(L("粘贴截图"))
            self.shot.setToolTip(L("Wayland 下请用系统截图工具，再按 Ctrl+V 粘贴或导入图片。"))
        self.hottext = txt("", 11, GRAY)
        self.hottext.setAlignment(Qt.AlignCenter)
        self.files = btn(L("导入"), "file", self.open_files, "line", L("可多选图片和 PDF，Ctrl+O"), 36)
        self.paste_btn = btn(L("粘贴"), "paste", self.paste, "line", L("粘贴剪贴板中的图片或文件"), 36)
        add(
            sidebar,
            brand,
            12,
            self.shot,
            self.hottext,
            3,
            add(horizontal(None, 7), self.files, self.paste_btn),
        )
        self.rail_tools(sidebar)
        self.lang_btn = btn("Language", "language", self.configure, "line", h=32)
        self.lang_btn.setObjectName("languages")
        self.lang_btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.lang_btn.setToolTip(L("界面语言") + " / " + L("识别语言"))
        self.lang_btn.setAccessibleName(L("界面语言") + " / " + L("识别语言"))
        sidebar.addWidget(self.lang_btn)
        self.counter = txt(L("本次会话"), 13, GRAY, True)
        self.clearbtn = btn("", "trash", self.clear_session, tip=L("清空本次会话，不影响原文件"), h=29)
        add(sidebar, add(horizontal(None, 4, (4, 0, 0, 0)), self.counter, 0, self.clearbtn))
        self.list = QListWidget()
        self.list.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.currentRowChanged.connect(self.select)
        self.list.setSelectionMode(QListWidget.SingleSelection)
        self.list.setSpacing(1)
        self.empty = txt(L("还没有识别记录"), 12, "#929bb1")
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty_holder = QStackedWidget()
        self.empty_holder.addWidget(self.empty)
        self.empty_holder.addWidget(self.list)
        sidebar.addWidget(self.empty_holder, 1)
        state = QLabel()
        state.setPixmap(icon("local", "#12977d", 18).pixmap(18, 18))
        self.pref = btn("", "settings", self.configure, tip=L("快捷键、托盘与 AI 设置"), h=33)
        add(
            sidebar,
            line(),
            add(
                horizontal(None, 7, (5, 5, 0, 0)),
                state,
                txt(L("本地离线识别"), 12, "#157764", True),
                0,
                self.pref,
            ),
        )
        layout.addWidget(rail)
        main = vertical(None, 15, (24, 17, 24, 12))
        self.extractbtn = btn(L("提取字段"), "table", self.extract, "line", h=35)
        self.batchbtn = btn(L("批量导出"), "save", self.export_many, "line", h=35)
        self.retry_failed = btn(L("重试未完成"), "refresh", self.retry_pending, "soft", h=35)
        self.home = btn("", "plus", self.home_page, tip=L("新建识别，已有结果仍保留在左侧"), h=34)
        self.title = txt(L("识别工作台"), 20, INK, True)
        top = add(
            horizontal(None, 7),
            self.title,
            self.home,
            0,
            self.retry_failed,
            self.extractbtn,
            self.batchbtn,
        )
        add(main, top, line())
        self.pages = QStackedWidget()
        self.start = Start(self)
        self.desk = Desk(self)
        self.pages.addWidget(self.start)
        self.pages.addWidget(self.desk)
        main.addWidget(self.pages, 1)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(4)
        self.progress.hide()
        self.status = txt("", 12, GRAY)
        self.status.setMinimumWidth(0)
        self.status.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.pause_btn = btn(L("暂停队列"), fn=self.pause, role="line", h=28)
        self.stop_btn = btn(L("停止"), "stop", self.stop, tip=L("停止后保留已完成的结果"), h=28)
        self.footer = txt("", 11, "#8590a6")
        self.language_status()
        row = horizontal(None, 4)
        row.addWidget(self.status, 1)
        add(row, self.pause_btn, self.stop_btn, self.footer)
        main.addWidget(self.progress)
        main.addLayout(row)
        layout.addLayout(main, 1)

    def language_status(self):
        code = {"zh": "ZH+EN", "zh-Hant": "ZH-TW"}.get(ocr.ACTIVE, ocr.ACTIVE.upper())
        self.footer.setText(ai.profile_label(core.PROFILE) + " · " + code + " · CPU")
        self.lang_btn.setText(languages.LOCALES[languages.language()] + "  ·  OCR " + code)

    def apply_languages(self, interface, recognition):
        if self.job or self.extra or self.api or self.capturing or self.session:
            return False
        ocr.activate(recognition)
        if interface != languages.language():
            default_fields = self.fields == L("报价编号，日期，交货期，合计")
            old_demo = L("示例 · 设备配件报价单")
            idx = self.list.currentRow()
            tab = self.desk.stack.currentIndex()
            previous = self.items
            saved_current = self.current
            prompt = self.desk.prompt.text()
            assistant = self.desk.choice.currentIndex()
            self.setUpdatesEnabled(False)
            try:
                languages.select(interface, QApplication.instance())
                init_style(QApplication.instance())
                if default_fields:
                    self.fields = L("报价编号，日期，交货期，合计")
                for item in previous:
                    if not item.path and item.label == old_demo:
                        item.label = L("示例 · 设备配件报价单")
                old = self.takeCentralWidget()
                old.hide()
                old.deleteLater()
                self.items = []
                self.rows = {}
                self.build_surface()
                self.desk.choice.setCurrentIndex(assistant)
                self.desk.prompt.setText(prompt)
                if previous:
                    self.append_items(previous)
                    self.list.setCurrentRow(idx)
                    if idx >= 0:
                        self.desk.tabs[tab].click()
                self.current = saved_current
                if self.local:
                    self.api_btn.setText(L("API 运行中"))
                if self.tray:
                    self.tray.setToolTip(L("映字舟 OCR"))
                    entries = [a for a in self.tray.contextMenu().actions() if not a.isSeparator()]
                    labels = [
                        "打开映字舟",
                        "截图识别",
                        "粘贴图片",
                        "完成录制或长截图",
                        "偏好设置",
                        "退出映字舟",
                    ]
                    for entry, key in zip(entries, labels):
                        entry.setText(L(key))
                self.update_state()
                self.hottext.setText(
                    L("未启用全局快捷键")
                    if self.active_hot == "关闭"
                    else self.hot_label(self.active_hot)
                )
            finally:
                self.setUpdatesEnabled(True)
        self.language_status()
        if not self.test:
            st = settings()
            st.setValue("language", interface)
            st.setValue("ocrLanguage", recognition)
            st.sync()
        return True

    def bind_actions(self, test):
        self.shortcuts = []
        for key, fn in [
            ("Ctrl+O", self.open_files),
            ("Ctrl+S", self.export_one),
            ("Ctrl+Shift+V", self.paste),
            ("Ctrl+N", self.home_page),
        ]:
            sh = QShortcut(QKeySequence(key), self)
            sh.activated.connect(fn)
            self.shortcuts.append(sh)
        QApplication.instance().installEventFilter(self)
        if not test:
            app = QApplication.instance()
            if desktop.WINDOWS:
                app.installNativeEventFilter(self.hotkey)
            if QSystemTrayIcon.isSystemTrayAvailable():
                self.tray = QSystemTrayIcon(QIcon(logo(32)), self)
                self.tray.setToolTip(L("映字舟 OCR"))
                menu = QMenu(self)
                menu.addAction(L("打开映字舟"), self.bring)
                menu.addAction(L("截图识别"), self.capture)
                menu.addAction(L("粘贴图片"), self.paste)
                menu.addAction(
                    L("完成录制或长截图"), lambda: self.session.finish(True) if self.session else None
                )
                menu.addSeparator()
                menu.addAction(L("偏好设置"), self.configure)
                menu.addAction(L("退出映字舟"), self.quit_all)
                self.tray.setContextMenu(menu)
                self.tray.activated.connect(
                    lambda ev: self.bring()
                    if ev in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick)
                    else None
                )
                self.tray.show()

    def eventFilter(self, ob, ev):
        if ev.type() == QEvent.KeyPress and self.isActiveWindow() and ev.matches(QKeySequence.Paste):
            data = QApplication.clipboard().mimeData()
            if data and (data.hasImage() or data.hasUrls()):
                self.paste()
                return True
        return super().eventFilter(ob, ev)

    @staticmethod
    def hot_label(key):
        if desktop.wayland():
            return L("系统截图后按 Ctrl+V")
        if desktop.WINDOWS:
            return key.replace("+", "  +  ")
        return L("窗口内 · {0}", QKeySequence(key).toString(QKeySequence.NativeText))

    def update_hot(self):
        self.active_hot = "关闭"
        self.hottext.setToolTip("")
        ok = self.test or self.hotkey.bind(self.hot)
        if not ok and self.hotkey.last_error == 1409 and self.hot == "Ctrl+Alt+X":
            backup = "Ctrl+Alt+Shift+X"
            if self.hotkey.bind(backup):
                self.active_hot = backup
                self.hottext.setText(L("备用  ") + backup)
                msg = L("Ctrl+Alt+X 已被占用，本次使用 ") + backup + L("。可在设置中更换。")
                self.hottext.setToolTip(msg)
                self.say(msg)
                return
        if not ok:
            text = L("快捷键已占用") if self.hotkey.last_error == 1409 else L("快捷键注册失败")
            self.hottext.setText(text + L("，请在设置中更换"))
            self.say(text + L("，可点击“截图识别”或在设置中更换。"))
        else:
            self.active_hot = self.hot
            self.hottext.setText(
                L("未启用全局快捷键") if self.hot == "关闭" else self.hot_label(self.hot)
            )

    def configure(self):
        if self.session or self.capturing:
            return
        self.bring()
        dialog = Preferences(self)
        if dialog.exec() != QDialog.Accepted:
            return
        self.hot = dialog.hot.currentData()
        self.clip = dialog.clip.isChecked()
        self.to_tray = dialog.tray.isChecked()
        self.model = dialog.model.text().strip()
        self.url = dialog.url.text().strip()
        self.token = dialog.token.text().strip()
        if not self.test:
            st = settings()
            for key in ["hot", "clip", "to_tray", "model", "url"]:
                st.setValue(key, getattr(self, key))
        if dialog.languages.isEnabled():
            self.apply_languages(dialog.languages.ui.currentData(), dialog.languages.ocr.currentData())
        self.say(L("已保存设置"))
        self.update_hot()

    def bring(self):
        if self.session or self.capturing:
            return
        if self.isMinimized():
            self.showNormal()
        else:
            self.show()
        self.raise_()
        self.activateWindow()

    def say(self, text):
        self.status.setToolTip(text)
        self.status.setText(
            self.status.fontMetrics().elidedText(text, Qt.ElideRight, max(self.status.width() - 4, 460))
        )

    def home_page(self):
        self.list.setCurrentRow(-1)
        self.pages.setCurrentIndex(0)

    def good(self):
        return [it for it in self.items if "text" in it.result and it.result["text"].strip()]

    def update_state(self):
        busy = self.job is not None or self.extra is not None
        good = bool(self.good())
        for b in [
            self.files,
            self.paste_btn,
            self.shot,
            self.movie_btn,
            self.long_btn,
            self.flow_btn,
            self.engine_btn,
            self.hist_btn,
        ] + self.start.quick:
            b.setEnabled(not busy)
        for b in [self.extractbtn, self.batchbtn]:
            b.setVisible(good)
        self.home.setVisible(bool(self.items))
        self.retry_failed.setVisible(
            not busy and any(it.path and "text" not in it.result for it in self.items)
        )
        self.desk.retry.setEnabled(not busy)
        self.desk.turn.setEnabled(not busy and not self.desk.view.im.isNull())
        self.desk.more.setEnabled(not busy and not self.api)
        self.desk.ask.setEnabled(not busy and not self.api)
        for b in (self.doc_btn, self.vision_btn, self.trans_btn, self.eraser_btn):
            b.setEnabled(not busy and not self.api)
        self.empty_holder.setCurrentIndex(int(bool(self.items)))
        self.counter.setText(L("本次会话   {0}", len(self.items)) if self.items else L("本次会话"))
        self.clearbtn.setVisible(bool(self.items) and not busy and not self.api)
        self.progress.setVisible(busy)
        self.stop_btn.setVisible(busy)
        self.pause_btn.setVisible(self.job is not None and len(self.current) > 1)
        self.footer.setVisible(not busy)

    def append_items(self, entries):
        self.current = entries
        if not entries:
            return
        self.list.blockSignals(True)
        for it in entries:
            if it in self.items:
                continue
            li = QListWidgetItem()
            li.setSizeHint(QSize(175, 56))
            li.setToolTip(it.path or it.label)
            self.list.addItem(li)
            self.items.append(it)
            row = TaskRow(it)
            self.rows[it] = row
            self.list.setItemWidget(li, row)
        self.list.blockSignals(False)
        self.progress.setRange(0, len(entries))
        pos = self.items.index(entries[0])
        if self.list.currentRow() == pos:
            self.select(pos)
        else:
            self.list.setCurrentRow(pos)
        self.update_state()

    def select(self, i):
        if i < 0 or i >= len(self.items):
            self.pages.setCurrentIndex(0)
            return
        it = self.items[i]
        self.pages.setCurrentIndex(1)
        self.desk.load(it)
        self.update_state()
        if not self.job and not self.extra:
            self.describe(it)

    def describe(self, it):
        result = it.result
        if it.error:
            self.say(it.error)
        elif result.get("qr_only"):
            self.say(L("已读出二维码内容，可在右侧复制。未自动打开链接。"))
        elif result.get("qr_codes"):
            self.say(L("已保留图片文字。点击原图下方的“二维码”可查看并复制码内内容。"))
        elif result.get("flow_error"):
            self.say(L("流程未完成 · ") + result["flow_error"])
        elif "text" in result:
            n = len(result.get("uncertain", []))
            hint = (
                L("有 {0} 处置信度较低，点击“标出文字”查看橙色标记", n)
                if n
                else L("拖选原图文字后按 Ctrl+C，滚轮缩放")
            )
            self.say(
                L("识别耗时 {0:.2f} 秒  ·  ", result["elapsed"]) + hint
                if result["text"]
                else L("没有识别到文字，请检查图片或调整方向。")
            )
        else:
            self.say(L(it.status))

    def remove_current(self):
        if self.job or self.extra or self.api:
            return
        idx = self.list.currentRow()
        if idx < 0:
            return
        it = self.items.pop(idx)
        self.rows.pop(it, None)
        self.list.blockSignals(True)
        self.list.takeItem(idx)
        self.list.blockSignals(False)
        self.desk.item = None
        self.desk.view.load(QImage(), [])
        if self.items:
            self.select(self.list.currentRow())
        else:
            self.home_page()
        self.current = []
        self.update_state()

    def clear_session(self):
        if self.job or self.extra or self.api:
            return
        if (
            QMessageBox.question(
                self,
                L("清空会话"),
                L("清空所有识别结果和未导出的编辑？原文件不会被删除。"),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            != QMessageBox.Yes
        ):
            return
        self.items = []
        self.current = []
        self.rows = {}
        self.list.clear()
        self.desk.item = None
        self.desk.view.load(QImage(), [])
        self.desk.editor.clear()
        self.desk.ai.clear()
        self.desk.table.clear()
        self.home_page()
        self.update_state()
        self.say(L("已清空本次会话"))

    def start_job(self, entries, *, auto=False, pin=False, language=None):
        if self.job or self.extra or self.session:
            self.say(L("请等待当前任务完成，或先停止队列。"))
            return
        if not entries:
            return
        self.current = []
        self.copy_next = auto
        self.pin_next = pin
        self.pause_btn.setText(L("暂停队列"))
        self.progress.setRange(0, 0)
        self.say(L("正在准备本地识别…"))
        self.job = Queue(entries)
        if language:
            self.job.language = language
        self.job.ready.connect(self.append_items)
        ops = self.library.data["flows"].get(self.library.data["auto"])
        if ops:
            self.job.workflow = lambda text, grid: self.library.apply(ops, text, grid)
        self.job.change.connect(self.change)
        self.job.completed.connect(self.done)
        self.job.alert.connect(self.say)
        self.job.finished.connect(self.finish_job)
        self.update_state()
        self.job.start()

    def change(self, it, status):
        it.status = status
        self.rows[it].refresh()
        count = self.current.index(it) + 1
        status = L(status)
        if "等待" in it.status:
            status = (
                L("等待本机批量处理条件（可用内存 ≥ 8 GB，提交率 < 80%，队列空闲）")
                if desktop.WINDOWS
                else L("等待批量队列")
            )
        self.say(f"{count}/{len(self.current)}   {status}")
        if it is self.desk.item:
            self.desk.editor.setPlaceholderText(status + "…")

    def done(self, it, result):
        it.error = result.get("error", "")
        it.result = result
        it.status = (
            "无法识别"
            if it.error
            else (
                "已读出二维码"
                if result.get("qr_only")
                else "已完成"
                if result["text"]
                else "未检测到文字"
            )
        )
        self.rows[it].refresh()
        if it is self.desk.item:
            self.desk.load(it, True)
        self.progress.setValue(self.current.index(it) + 1)
        if self.copy_next and result.get("text") and not result.get("qr_only"):
            QApplication.clipboard().setText(result["text"])
        if self.pin_next:
            if self.wait_pin in self.pins:
                self.wait_pin.view.load(it.original(), result.get("boxes", []))
            self.wait_pin = None

    def finish_job(self):
        self.job.deleteLater()
        self.job = None
        translate, self.translate_next = self.translate_next, False
        task, self.vision_next = self.vision_next, ""
        for it in self.current:
            if not it.result and not it.error:
                it.status = "已停止"
                self.rows[it].refresh()
                if it is self.desk.item:
                    self.desk.editor.setPlaceholderText(L("已停止，点击重新识别可单独处理。"))
        self.update_state()
        if self.quit_soon:
            if not self.api:
                self.close()
            return
        if self.current and all(it.result or it.error for it in self.current):
            if len(self.current) == 1:
                self.describe(self.current[0])
                if task and not self.current[0].error:
                    self.list.setCurrentRow(self.items.index(self.current[0]))
                    self.vision_page(task)
                elif translate and self.current[0].result.get("boxes"):
                    self.list.setCurrentRow(self.items.index(self.current[0]))
                    self.translate_current()
                elif "ai" in self.current[0].result:
                    self.desk.switch(2)
                if (
                    self.copy_next
                    and self.current[0].result.get("text")
                    and not self.current[0].result.get("qr_only")
                ):
                    self.say(L("识别完成，文字已复制到剪贴板"))
            else:
                n = sum(bool(it.result.get("text")) for it in self.current)
                self.say(
                    L("已处理 {0} 项，识别到文字 {1} 项。可逐项校对或批量导出。", len(self.current), n)
                )
            if any(it.result.get("flow_error") for it in self.current):
                self.say(L("部分流程执行失败，已保留原识别结果。请检查工作流和插件。"))

    def stop(self):
        if self.extra:
            self.extra.stop.set()
            self.say(L("正在停止本地处理…"))
        if self.job:
            self.job.cancel()
            self.say(L("正在安全停止，当前页结束后退出队列。"))

    def pause(self):
        if not self.job:
            return
        if self.job.resume.is_set():
            self.job.resume.clear()
            self.pause_btn.setText(L("继续队列"))
            self.say(L("当前页处理完后暂停"))
        else:
            self.job.resume.set()
            self.pause_btn.setText(L("暂停队列"))
            self.say(L("继续处理队列"))

    def demo(self):
        try:
            image = qimage(core.sample())
        except OSError as exc:
            self.say(str(exc))
            return
        self.start_job([Item(L("示例 · 设备配件报价单"), image=image)], language="zh")

    def retry_pending(self):
        entries = [it for it in self.items if it.path and "text" not in it.result]
        if self.job or self.extra or not entries:
            return
        for it in entries:
            it.result = {}
            it.error = ""
            it.status = "等待识别"
            self.rows[it].refresh()
        self.start_job(entries)

    def rerun(self):
        it = self.desk.item
        if not it or self.job or self.extra:
            return
        if (
            it.result.get("text")
            and QMessageBox.question(
                self, L("重新识别"), L("将重新识别原图，当前页的文字和表格修改会被替换。继续吗？")
            )
            != QMessageBox.Yes
        ):
            return
        it.status = "等待识别"
        it.error = ""
        it.result = {}
        self.rows[it].refresh()
        self.desk.load(it)
        self.start_job([it])

    def rotate(self):
        if self.desk.view.im.isNull():
            return
        self.start_job(
            [
                Item(
                    L("旋转 · ") + self.desk.item.label,
                    image=self.desk.view.im.transformed(QTransform().rotate(90)),
                )
            ]
        )

    def open_files(self):
        if self.job or self.extra:
            return
        files = QFileDialog.getOpenFileNames(
            self,
            L("导入图片或 PDF"),
            "",
            L("图片与 PDF (*.png *.jpeg *.jpg *.webp *.bmp *.tif *.tiff *.pdf)"),
        )[0]
        if files:
            self.import_files(files)

    def import_files(self, paths):
        files = []
        for p in paths:
            if not p:
                continue
            f = Path(p)
            if f.is_dir():
                files.extend(
                    str(a) for a in sorted(f.iterdir()) if a.suffix.lower() in core.EXT and a.is_file()
                )
            elif f.is_file() and f.suffix.lower() in core.EXT:
                files.append(str(f))
        if not files:
            self.say(L("未找到可识别的图片或 PDF 文件。"))
            return
        files = list(dict.fromkeys(files))
        if len(files) == 1 and files[0].lower().endswith(".pdf"):
            try:
                count = core.pages(files[0])
            except Exception:
                self.say(L("PDF 无法打开，请检查文件是否损坏或受密码保护。"))
                return
            if count > 1:
                choice = PdfPages(self, files[0], count)
                if choice.exec() != QDialog.Accepted:
                    return
                if choice.chosen:
                    self.start_job(
                        [
                            Item(Path(files[0]).name + f" · {num}/{count}", files[0], num - 1)
                            for num in choice.chosen
                        ]
                    )
                    return
                if choice.single:
                    num = choice.spin.value()
                    self.start_job([Item(Path(files[0]).name + f" · {num}/{count}", files[0], num - 1)])
                    return
        self.start_job(files)

    def paste(self):
        if self.session or self.capturing:
            return
        self.bring()
        if self.job or self.extra:
            self.say(L("当前任务尚未结束"))
            return
        d = QApplication.clipboard().mimeData()
        if d and d.hasUrls() and any(x.isLocalFile() for x in d.urls()):
            self.import_files([x.toLocalFile() for x in d.urls()])
        elif d and d.hasImage():
            im = QApplication.clipboard().image()
            if not im.isNull():
                self.start_job([Item(L("剪贴板 · ") + self.stamp(), image=im.copy())])
        else:
            self.say(L("剪贴板里没有图片，请先复制一张图片或文件。"))

    def dragEnterEvent(self, e):
        if not self.job and e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        if self.job or self.extra:
            return
        self.import_files([x.toLocalFile() for x in e.mimeData().urls()])
        e.acceptProposedAction()

    def stamp(self):
        return QTime.currentTime().toString("HH:mm:ss")

    def capture(self, kind="ocr"):
        if self.session:
            return self.session.finish(True)
        if self.capturing or self.job or self.extra or self.api or QApplication.activeModalWidget():
            return
        if desktop.wayland():
            self.bring()
            clipboard = QApplication.clipboard().mimeData()
            if not self.test and clipboard and clipboard.hasImage() and kind in ("ocr", False):
                self.paste()
                return
            self.say(L("Wayland 下请用系统截图工具，再按 Ctrl+V 粘贴或导入图片。"))
            return
        if desktop.MAC and not self.test:
            try:
                allowed = desktop.screen_access()
            except (OSError, AttributeError):
                allowed = False
            if not allowed:
                self.bring()
                self.say(L("请在系统设置中允许录屏，然后重启应用。也可用 ⌃⇧⌘4 截图后粘贴。"))
                return
        self.intent = kind if isinstance(kind, str) else "ocr"
        self.capturing = True
        self.was_visible = self.isVisible() and not self.isMinimized()
        self.hide()
        QTimer.singleShot(165, self.shoot)

    def shoot(self):
        try:
            rects = window_rects()
            captures = []
            for screen in QApplication.screens():
                pix = screen.grabWindow(0)
                if not pix.isNull():
                    captures.append((pix.toImage(), screen.geometry(), pix.devicePixelRatio()))
            if not captures:
                raise RuntimeError(L("没有可截取的屏幕"))
            for im, geo, dpr in captures:
                layer = Capture(im, geo, dpr, rects)
                layer.set_intent(self.intent)
                layer.done.connect(self.captured)
                self.covers.append(layer)
                layer.show()
                layer.setGeometry(geo)
                layer.raise_()
            active = next(
                (c for c in self.covers if c.geometry().contains(QCursor.pos())), self.covers[0]
            )
            active.activateWindow()
            active.setFocus()
        except Exception:
            self.captured("cancel", QImage())
            self.bring()
            self.say(L("截屏失败，请检查系统权限或显示器状态。"))

    def captured(self, act, im):
        layer = self.sender()
        region = (
            layer.rect_sel.translated(layer.geo.topLeft()) if isinstance(layer, Capture) else QRect()
        )
        for x in self.covers:
            x.close()
        self.covers = []
        self.capturing = False
        if act in ("cancel", "color"):
            if self.was_visible:
                self.bring()
            if act == "color":
                self.say(L("已复制颜色值"))
            return
        if im.isNull():
            self.bring()
            self.say(L("选区为空，请重新框选"))
            return
        if act in ("scroll", "manual", "mp4", "gif"):
            self.media_start(act, region)
            return
        if act == "erase":
            self.bring()
            self.repair(im)
            return
        self.translate_next = act == "translate"
        self.vision_next = act[3:] if act.startswith("vl-") else ""
        if act in ("copy", "save"):
            if self.was_visible:
                self.bring()
            if act == "copy":
                QApplication.clipboard().setImage(im)
                self.say(L("已复制截图"))
            else:
                self.save_image(im)
            return
        if act == "pin":
            if self.was_visible:
                self.bring()
            self.wait_pin = self.open_pin(im, [])
        else:
            self.bring()
        self.start_job(
            [Item(L("截图 · ") + self.stamp(), image=im)],
            auto=act == "ocr" and self.clip,
            pin=act == "pin",
        )

    def open_pin(self, im, boxes):
        p = Pin(im, boxes)
        self.pins.append(p)
        p.destroyed.connect(lambda obj=None, x=p: self.pins.remove(x) if x in self.pins else None)
        p.show()
        return p

    def pin_current(self):
        if self.desk.item and not self.desk.view.im.isNull():
            self.open_pin(self.desk.view.im, self.desk.item.result.get("boxes", []))

    def scan_qr(self):
        im = self.desk.view.im
        if im.isNull():
            return
        values = self.desk.item.result.get("qr_codes") if self.desk.item else None
        try:
            code = "\n".join(values) if values else core.read_qr(pil(im))
        except Exception:
            self.say(L("二维码解码异常，请检查程序是否完整解压后重试。"))
            return
        if not code:
            self.say(L("未读到完整二维码，请保留四周白边，避免裁掉定位方块。"))
            return
        win = QDialog(self)
        win.setWindowTitle(L("二维码内容"))
        win.resize(515, 260)
        col = vertical(win, 12, 17)
        preview = QPlainTextEdit()
        preview.setReadOnly(True)
        preview.setPlainText(code)
        add(
            col,
            txt(L("二维码内容"), 15, INK, True),
            preview,
            txt(L("仅显示文字，链接不会自动打开。"), 12, GRAY),
            add(
                horizontal(),
                0,
                btn(L("取消"), fn=win.reject, role="line"),
                btn(L("复制内容"), "copy", win.accept, "primary"),
            ),
        )
        if win.exec() == QDialog.Accepted:
            QApplication.clipboard().setText(code)
            self.say(L("已复制二维码内容"))
        win.deleteLater()

    def guard_path(self, path, extensions):
        target = Path(path).resolve()
        if target.suffix.lower() not in extensions:
            raise ValueError(L("请选择匹配的文件扩展名"))
        if any(it.path and Path(it.path).resolve() == target for it in self.items):
            raise ValueError(L("请另存到其他位置，保留已导入的原文件"))

    def save_image(self, im=None):
        im = im if im is not None else self.desk.view.im
        if im.isNull():
            return
        filename = L("映字舟-") + QDateTime.currentDateTime().toString("yyyyMMdd-HHmmss") + ".png"
        path = QFileDialog.getSaveFileName(self, L("保存图片"), filename, L("PNG 图片 (*.png)"))[0]
        if path:
            try:
                self.guard_path(path, [".png"])
                if not im.save(path, "PNG"):
                    raise OSError(L("无法写入文件，请更换保存位置"))
                self.say(L("已保存图片"))
            except Exception as e:
                QMessageBox.warning(self, L("保存失败"), str(e))

    def export_one(self):
        desk = self.desk
        if self.pages.currentIndex() != 1 or not desk.item or not desk.content().strip():
            return
        tab = desk.stack.currentIndex()
        name = (
            Path(desk.item.path).stem
            if desk.item.path
            else L("映字舟-") + QDate.currentDate().toString("yyyyMMdd")
        )
        tab_opts = (
            "Excel (*.xlsx)" if tab == 1 else L("Word 文档 (*.docx);;纯文本 (*.txt);;Markdown (*.md)")
        )
        path, chosen = QFileDialog.getSaveFileName(self, L("导出当前结果"), name, tab_opts)
        if not path:
            return
        try:
            if tab == 1:
                self.guard_path(path, [".xlsx"])
                core.write_book(path, [(name, desk.item.result["table"])])
            else:
                self.guard_path(path, [".txt", ".md", ".docx"])
                core.export_text(path, [(name, desk.content())])
            self.say(L("已导出  ") + Path(path).name)
        except Exception as ex:
            QMessageBox.warning(self, L("无法导出"), str(ex)[:180])

    def export_many(self):
        items = self.good()
        if not items:
            return
        if any(it.result.get("ai") for it in items):
            choice = QMessageBox.question(
                self,
                L("导出内容"),
                L("使用“处理”页的结果导出？没有处理结果的项将保留原识别文字。"),
                QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel,
                QMessageBox.No,
            )
            if choice == QMessageBox.Cancel:
                return
            if choice == QMessageBox.Yes:
                path, _ = QFileDialog.getSaveFileName(
                    self,
                    L("批量导出处理结果"),
                    L("映字舟处理结果"),
                    L("Word (*.docx);;Markdown (*.md);;纯文本 (*.txt)"),
                )
                if path:
                    try:
                        self.guard_path(path, [".docx", ".md", ".txt"])
                        core.export_text(
                            path, [(it.label, it.result.get("ai") or it.result["text"]) for it in items]
                        )
                        self.say(L("已导出 {0} 项", len(items)))
                    except Exception as e:
                        QMessageBox.warning(self, L("导出失败"), str(e))
                return
        path, _ = QFileDialog.getSaveFileName(
            self,
            L("批量导出已完成的结果"),
            L("映字舟汇总"),
            L(
                "Excel 每项一张工作表 (*.xlsx);;Word 合并文档 (*.docx);;合并纯文本 (*.txt);;Markdown (*.md)"
            ),
        )
        if not path:
            return
        try:
            self.guard_path(path, [".xlsx", ".docx", ".txt", ".md"])
            if path.lower().endswith(".xlsx"):
                core.write_book(
                    path,
                    [
                        (
                            it.label,
                            it.result.get("table") or [[s] for s in it.result["text"].splitlines()],
                        )
                        for it in items
                    ],
                )
            else:
                core.export_text(path, [(it.label, it.result["text"]) for it in items])
            self.say(L("已批量导出 {0} 项", len(items)))
        except Exception as ex:
            QMessageBox.warning(self, L("无法导出"), str(ex)[:180])

    def extract(self):
        if self.good():
            show_panel(FieldDialog(self, self.good()))

    def assist(self):
        it = self.desk.item
        if not it or not it.result.get("text") or self.api or self.extra or self.job:
            self.say(L("请等待识别完成后再试。"))
            return
        if not self.url or not self.model:
            self.configure()
            if not self.url or not self.model:
                return
        prompts = [
            L("翻译成自然的简体中文，保留数字和型号，仅返回译文。"),
            "Translate to English. Keep all numbers and model identifiers. Return only the translation.",
            L("仅校对 OCR 错字，保留原格式、数字和型号。"),
            L("提炼原文要点，保留关键数字。"),
            self.desk.prompt.text().strip(),
        ]
        prompt = prompts[self.desk.choice.currentIndex()]
        body = it.result["text"]
        if not prompt:
            self.say(L("请输入处理指令。"))
            return
        if (
            QMessageBox.question(
                self,
                L("确认处理文字"),
                L(
                    "将本页 {0} 字与处理指令发送至\n{1}\n模型  {2}\n\n不包含原图。请确认内容适合发送，服务商可能计费。",
                    len(body),
                    self.url,
                    self.model,
                ),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            != QMessageBox.Yes
        ):
            return
        self.api = TextAssist(it, self.url, self.token, self.model, prompt, body)
        self.api.output.connect(self.received)
        self.api.finished.connect(self.api_finished)
        self.api.start()
        self.desk.ask.setEnabled(False)
        self.update_state()
        self.say(L("正在处理文字…"))

    def received(self, it, result, ok):
        if ok:
            it.result["ai"] = result
            if it is self.desk.item:
                self.desk.ai.setPlainText(result)
        self.say(L("已返回处理结果") if ok else result)

    def api_finished(self):
        self.api.deleteLater()
        self.api = None
        self.desk.ask.setEnabled(True)
        self.update_state()
        if self.quit_soon and not self.job:
            self.close()

    def quit_all(self):
        self.quit_soon = True
        self.close()

    def closeEvent(self, e):
        if self.to_tray and self.tray and not self.quit_soon:
            self.hide()
            e.ignore()
            return
        modal = QApplication.activeModalWidget()
        if modal and modal is not self:
            modal.reject()
            if QApplication.activeModalWidget():
                self.quit_soon = True
                e.ignore()
                QTimer.singleShot(650, self.close)
                return
        if self.job or self.extra or self.api:
            self.quit_soon = True
            self.stop()
            self.say(L("正在结束当前任务，完成后将自动退出…"))
            e.ignore()
            return
        self.quit_soon = True
        if self.session:
            self.session.finish(True)
        if self.local:
            self.local.close()
            self.local = None
        self.track_clip = False
        self.clips.clear()
        if not self.test:
            QApplication.clipboard().dataChanged.disconnect(self.clip_change)
        if self.tray:
            self.tray.hide()
        self.hotkey.release()
        QApplication.instance().removeEventFilter(self)
        if not self.test and desktop.WINDOWS:
            QApplication.instance().removeNativeEventFilter(self.hotkey)
        for x in self.covers + list(self.pins):
            x.close()
        e.accept()
        if not self.test:
            QApplication.quit()


def start():
    if sys.argv[1:] == ["--version"]:
        print("GlyphSkiff OCR 2.3.1")
        return 0
    if "--self-test" in sys.argv:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication(sys.argv)
    checking = "--self-test" in sys.argv
    pref = settings()
    languages.select("zh" if checking else languages.initial(pref, QLocale.system().name()), app)
    requested = "zh" if checking else pref.value("ocrLanguage", "zh")
    missing = requested not in ocr.LANGUAGES or not ocr.ready(requested)
    ocr.activate("zh" if missing else requested)
    app.setQuitOnLastWindowClosed(False)
    init_style(app)
    if "--self-test" in sys.argv:
        from verify import check

        return check(app)
    key = "ShiziOCR_02_" + (
        os.environ.get("USERNAME", "desktop") if desktop.WINDOWS else str(os.getuid())
    )
    sock = QLocalSocket()
    sock.connectToServer(key)
    if sock.waitForConnected(240):
        sock.disconnectFromServer()
        return 0
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.UserAccessOption)
    server.listen(key)
    w = Window()
    if missing:
        w.say(L("识别模型缺失，已切回中文和英文。"))

    def focus_existing():
        other = server.nextPendingConnection()
        if other:
            other.disconnectFromServer()
            other.deleteLater()
        if not w.capturing and not w.session:
            w.bring()

    server.newConnection.connect(focus_existing)
    w.show()
    return app.exec()


def report_error(typ, val, tb):
    # Bound diagnostics, and do not include images, raw OCR output or API keys.
    try:
        folder = desktop.app_data()
        folder.mkdir(parents=True, exist_ok=True)
        frames = "\n".join(
            f"{Path(e.filename).name} {e.name} {e.lineno}" for e in traceback.extract_tb(tb)[-10:]
        )
        (folder / "last-error.txt").write_text(typ.__name__ + "\n" + frames, encoding="utf8")
    except Exception:
        pass


if __name__ == "__main__":
    if "--self-test" not in sys.argv:
        sys.excepthook = report_error
    sys.exit(start())
