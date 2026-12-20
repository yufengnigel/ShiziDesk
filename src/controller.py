"""User-triggered desktop actions in the second-generation workbench."""

from languages import L
import desktop

from PySide6.QtCore import QDateTime, QSize
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap, Qt
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QMenu, QMessageBox, QPushButton
from ui import BLUE, add, btn, font, horizontal, icon, line, pil, qimage, settings
import re
import core
import intelligence as ai
from jobs import Item
from automation import Library
from media import Session
from tools_ui import (
    History,
    Worker,
    Repair,
    ImageTranslation,
    ApiPanel,
    Workflow,
    EnginePanel,
    error,
)


class DropButton(QPushButton):
    def __init__(self, label, key, role, h):
        super().__init__(label)
        self.setProperty("role", role)
        self.setFont(font(13, role == "soft"))
        self.tint = BLUE if role == "soft" else "#45526c"
        self.setIcon(icon(key, self.tint))
        self.setIconSize(QSize(17, 17))
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(h)
        self.setStyleSheet("QPushButton{padding:0px 18px 0px 7px}")

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(self.tint), 1.45, Qt.SolidLine, Qt.RoundCap))
        x = self.width() - 12
        y = self.height() // 2
        p.drawLine(x - 3, y - 1, x, y + 2)
        p.drawLine(x, y + 2, x + 3, y - 1)
        p.end()


def menu_button(label, key, actions, role="line", h=34):
    b = DropButton(label, key, role, h)
    menu = QMenu(b)
    for text, fun in actions:
        if not text:
            menu.addSeparator()
        else:
            menu.addAction(text, lambda checked=False, f=fun: f())
    b.setMenu(menu)
    return b


def show_panel(dialog):
    try:
        return dialog.exec()
    finally:
        dialog.deleteLater()


class Features:
    def init_features(self):
        self.library = Library(self.test)
        self.local = None
        self.extra = None
        self.session = None
        self.intent = "ocr"
        self.translate_next = False
        self.track_clip = False
        self.suppress_history = False
        self.clips = []
        self.history_page = None
        self.effects = True
        self.vl_folder = "" if self.test else settings().value("vl_folder", "")
        profile = "standard" if self.test else settings().value("profile", "standard")
        core.set_profile(profile if profile in ai.OCR_PROFILES else "standard")
        if not self.test:
            QApplication.clipboard().dataChanged.connect(self.clip_change)

    def rail_tools(self, sidebar):
        self.long_btn = menu_button(
            L("长截图"),
            "long",
            [
                (L("自动向下滚动"), lambda: self.capture("scroll")),
                (L("手动滚动拼接"), lambda: self.capture("manual")),
            ],
            h=35,
        )
        self.movie_btn = menu_button(
            L("录屏"),
            "video",
            [
                (L("录制 MP4"), lambda: self.capture("mp4")),
                (L("录制 GIF 动图"), lambda: self.capture("gif")),
                ("", None),
            ],
            h=35,
        )
        if not desktop.WINDOWS:
            self.long_btn.menu().actions()[0].setVisible(False)
        if desktop.wayland():
            self.long_btn.hide()
            self.movie_btn.hide()
        blink = self.movie_btn.menu().addAction(
            L("显示鼠标和点击光圈") if desktop.WINDOWS else L("显示鼠标指针")
        )
        blink.setCheckable(True)
        blink.setChecked(self.effects)
        blink.toggled.connect(lambda x: setattr(self, "effects", x))
        self.hist_btn = btn(L("剪贴板"), "history", self.open_history, h=32)
        self.flow_btn = btn(L("工作流"), "flow", self.flows, tip=L("编辑流程、导入和管理文字插件"), h=32)
        self.engine_btn = btn(
            L("模型"),
            "stack",
            lambda: show_panel(EnginePanel(self)),
            tip=L("选择识别模式、管理离线模型"),
            h=32,
        )
        self.api_btn = btn(L("本机 API"), "server", lambda: show_panel(ApiPanel(self)), h=32)
        add(
            sidebar,
            add(horizontal(None, 6), self.long_btn, self.movie_btn),
            add(horizontal(None, 4), self.hist_btn, self.flow_btn),
            add(horizontal(None, 4), self.engine_btn, self.api_btn),
            line(),
        )

    def editing_tools(self):
        row = horizontal(None, 6)
        self.eraser_btn = btn(L("智能擦除"), "eraser", self.repair, "line", h=34)
        self.trans_btn = menu_button(
            L("本地翻译"),
            "language",
            [
                (L("原位翻译图片 · 英译中"), lambda: self.translate_current("en_zh")),
                (L("原位翻译图片 · 中译英"), lambda: self.translate_current("zh_en")),
                ("", None),
                (L("仅翻译文字 · 英译中"), lambda: self.translate_current("en_zh", False)),
                (L("仅翻译文字 · 中译英"), lambda: self.translate_current("zh_en", False)),
            ],
        )
        self.vision_btn = menu_button(
            L("视觉识别"),
            "ai",
            [(L(task), lambda k=task: self.vision_page(k)) for task in ai.VISION_TASKS],
            "soft",
        )
        self.doc_btn = menu_button(
            L("文档排版"),
            "doc",
            [
                (L("当前页转 Markdown"), self.as_markdown),
                (L("当前页导出结构化 Word"), lambda: self.export_document(False)),
                (L("会话合并为结构化 Word"), lambda: self.export_document(True)),
                ("", None),
                (L("将处理结果中的表格导入表格页"), self.restore_table),
            ],
        )
        add(
            row,
            self.eraser_btn,
            self.trans_btn,
            self.vision_btn,
            self.doc_btn,
            0,
            btn(L("运行流程"), "flow", self.flows, h=34),
        )
        return row

    def flows(self):
        if self.job or self.extra or self.api:
            return self.say(L("请等待当前任务结束再调整流程。"))
        show_panel(Workflow(self))

    def open_history(self):
        self.history_page = History(self)
        try:
            show_panel(self.history_page)
        finally:
            self.history_page = None

    def clip_change(self):
        if not self.track_clip or self.suppress_history:
            return
        mime = QApplication.clipboard().mimeData()
        if mime:
            self.collect(mime)

    def collect(self, mime):
        if not self.track_clip or self.suppress_history:
            return
        if mime.hasUrls() and any(u.isLocalFile() for u in mime.urls()):
            kind = "files"
            data = [u.toLocalFile() for u in mime.urls()[:256] if u.isLocalFile()]
        elif mime.hasImage():
            kind = "image"
            data = mime.imageData()
            if isinstance(data, QPixmap):
                data = data.toImage()
            if not isinstance(data, QImage) or data.isNull() or data.sizeInBytes() > 48000000:
                return
            data = data.copy()
        elif mime.hasText():
            kind = "text"
            data = mime.text()
            if (
                not data
                or len(data) > 200000
                or (self.local and self.local.secret in data)
                or (self.token and self.token in data)
            ):
                return
        else:
            return

        def size(k, v):
            return v.sizeInBytes() if k == "image" else len(str(v)) * 4

        self.clips[:] = [(k, x) for k, x in self.clips if k != kind or x != data]
        self.clips.insert(0, (kind, data))
        while len(self.clips) > 40 or sum(size(*a) for a in self.clips) > 64000000:
            self.clips.pop()
        if self.history_page:
            self.history_page.refresh()

    def new_image(self, title, im):
        self.start_job([Item(title + " · " + self.stamp(), image=im)])

    def repair(self, im=None):
        if self.job or self.extra:
            return
        im = self.desk.view.im if im is None else im
        if im.isNull():
            return
        if im.sizeInBytes() > 128000000:
            return self.say(L("图片过大，建议分段修复。"))
        dlg = Repair(self, im)
        if dlg.exec() == QDialog.Accepted:
            self.new_image(L("修复"), dlg.canvas.current)
        dlg.deleteLater()

    def set_result(self, it, value):
        it.result["ai"] = value
        if it is self.desk.item:
            self.desk.ai.setPlainText(value)
            self.desk.switch(2)

    def run_extra(self, fn, done, message):
        if self.extra or self.job or self.api:
            return self.say(L("请等待正在进行的处理完成。"))
        self.extra = Worker(fn)
        self.extra_result = None
        self.extra_done = done
        self.extra.ready.connect(self.extra_received)
        self.extra.finished.connect(self.extra_finished)
        self.progress.setRange(0, 0)
        self.update_state()
        self.say(message)
        self.extra.start()

    def extra_received(self, pair):
        self.extra_result = pair

    def extra_finished(self):
        stopped = self.extra.stop.is_set()
        self.extra.deleteLater()
        self.extra = None
        done = self.extra_done
        self.extra_done = None
        ok, value = self.extra_result or (False, L("未得到结果"))
        self.extra_result = None
        self.update_state()
        if self.quit_soon:
            self.close()
            return
        if stopped:
            return self.say(L("已停止处理。"))
        if ok:
            self.say(L("本地处理完成。"))
            try:
                done(value)
            except Exception as e:
                error(self, e)
        else:
            self.say(value)
            error(self, value)

    def translate_current(self, direction=None, image=True):
        it = self.desk.item
        if not it or not it.result.get("text"):
            return self.say(L("没有可翻译的文字。"))
        text = it.result["text"]
        if not direction:
            direction = "zh_en" if re.search("[\u3400-\u9fff]", text) else "en_zh"
        if not image:
            return self.run_extra(
                lambda stop: "\n".join(ai.translate(text.splitlines(), direction)),
                lambda v: self.set_result(it, v),
                L("正在离线翻译文字…"),
            )
        im = self.desk.view.im
        boxes = it.result.get("boxes", [])
        if im.isNull() or not boxes:
            return self.say(L("需要可读取的原图和识别框。"))

        def present(result):
            out, lines = result
            if show_panel(ImageTranslation(self, it, im, qimage(out), lines)) == QDialog.Accepted:
                self.set_result(it, "\n".join(lines))

        self.run_extra(
            lambda stop: ai.translate_image(pil(im), boxes, direction),
            present,
            L("正在翻译图片并还原文字位置…"),
        )

    def vision_page(self, task):
        it = self.desk.item
        im = self.desk.view.im
        if not it or im.isNull():
            return self.say(L("请先打开图片或文档页。"))

        def store(text):
            if task == "表格转结构":
                import documents

                grid = documents.parse_table(text)
                if grid:
                    text = documents.md_table(grid)
            self.set_result(it, text)
            self.say(L("已完成") + " · " + L(task) + L("。可在“处理”页校对、复制或导出。"))

        self.run_extra(
            lambda stop: ai.vision(pil(im), task, self.vl_folder, stop),
            store,
            L("PaddleOCR-VL 1.5  ·  正在本地解析，可按停止取消…"),
        )

    def as_markdown(self):
        import documents

        it = self.desk.item
        if it and it.result.get("text"):
            self.set_result(it, documents.markdown(it.result))

    def restore_table(self):
        import documents

        it = self.desk.item
        if not it:
            return
        grid = documents.parse_table(it.result.get("ai", ""))
        if not grid:
            return self.say(L("没有读到表格，请先用视觉识别解析表格，或生成 Markdown。"))
        if (
            it.result.get("table")
            and QMessageBox.question(self, L("替换表格"), L("用处理结果替换当前页的表格？"))
            != QMessageBox.Yes
        ):
            return
        it.result["table"] = grid
        it.result["kind"] = L("解析表格")
        self.desk.fill_grid(grid)
        self.desk.switch(1)

    def export_document(self, many):
        import documents

        items = self.good() if many else [self.desk.item]
        if not items or not items[0] or not items[0].result.get("text"):
            return self.say(L("没有可导出的内容。"))
        path = QFileDialog.getSaveFileName(
            self, L("导出结构化 Word"), L("映字舟文档.docx"), "Word (*.docx)"
        )[0]
        if path:
            try:
                self.guard_path(path, [".docx"])
                documents.word(path, [it.result for it in items])
                self.say(L("已导出 {0} 页结构化文档。", len(items)))
            except Exception as e:
                error(self, e)

    def media_start(self, act, region):
        screen = QApplication.screenAt(region.center())
        if (
            not screen
            or region.width() < 54
            or region.height() < (100 if act in ("scroll", "manual") else 48)
        ):
            self.bring()
            return self.say(L("选区太小，请重新框选大一些的区域。"))
        path = ""
        if act in ("mp4", "gif"):
            name = L("映字舟-") + QDateTime.currentDateTime().toString("yyyyMMdd-HHmmss") + "." + act
            path = QFileDialog.getSaveFileName(
                None, L("选择录制文件"), name, act.upper() + " (*." + act + ")"
            )[0]
            if not path:
                self.bring()
                return
            try:
                self.guard_path(path, ["." + act])
            except Exception as e:
                self.bring()
                return error(self, e)
        self.session = Session(screen, region, act, path, self.effects)
        self.session.ended.connect(self.media_end)
        self.session.begin()

    def media_end(self, image, message):
        self.session = None
        if self.quit_soon:
            return
        self.bring()
        if image is not None:
            self.new_image(L("长截图"), qimage(image))
        if message:
            self.say(message)
