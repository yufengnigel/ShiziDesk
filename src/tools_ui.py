from PIL import Image
from PySide6.QtCore import QMimeData, QPoint, QRect, QSize, QThread, QUrl, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QIcon, QImage, QPainter, QPen, QPixmap, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QInputDialog,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QSlider,
    QSpinBox,
    QTableWidgetItem,
    QWidget,
)
from ui import (
    BLUE,
    GRAY,
    INK,
    LINE,
    add,
    btn,
    font,
    horizontal,
    icon,
    panel,
    pil,
    qimage,
    settings,
    txt,
    vertical,
)
from pathlib import Path
import json
import threading
import core
import intelligence as ai
from automation import SCENES, DEFAULT_JS, LocalAPI, extract, names_from
from view import Canvas
from capture import inclusive_rect
from dialogs import Extract


class Worker(QThread):
    ready = Signal(object)

    def __init__(self, fn):
        super().__init__()
        self.fn = fn
        self.stop = threading.Event()

    def run(self):
        try:
            value = self.fn(self.stop)
            self.ready.emit((True, value))
        except Exception as e:
            self.ready.emit((False, str(e)[:220] or "无法处理，请检查配置。"))


def hint(s):
    message = txt(s, 12, GRAY)
    message.setWordWrap(True)
    return message


def act(label, fn, role="line", key=None):
    return btn(label, key, fn, role, h=34)


def entry(parent, heading, sub="", size=(680, 450)):
    parent.setWindowTitle(heading)
    parent.resize(*size)
    col = vertical(parent, 12, 20)
    add(col, txt(heading, 19, INK, True))
    if sub:
        col.addWidget(hint(sub))
    return col


def card_text(s=""):
    box = QPlainTextEdit()
    box.setStyleSheet(
        "QPlainTextEdit{padding:10px;border:1px solid #e0e5ee;border-radius:9px;background:white;}"
    )
    box.setPlainText(s)
    box.setFont(font(14))
    return box


def error(w, ex):
    QMessageBox.warning(w, "拾字 OCR", str(ex)[:215])


class FieldDialog(Extract):
    def __init__(self, w, items):
        super().__init__(w, items)
        self.w = w
        self.setMinimumWidth(710)
        r = horizontal()
        self.scene = QComboBox()
        self.scene.addItems(["选择提取模板"] + list(SCENES) + list(w.library.data["scenes"]))
        self.scene.currentTextChanged.connect(self.apply)
        add(
            r,
            self.scene,
            act("另存为模板", self.store, "soft", "save"),
            0,
            txt("支持同义字段与电话、邮箱、证号格式匹配", 12, GRAY),
        )
        self.layout().insertLayout(2, r)

    def apply(self, key):
        if key in SCENES:
            self.keys.setText(SCENES[key])
        elif key in self.w.library.data["scenes"]:
            self.keys.setText(self.w.library.data["scenes"][key])
        else:
            return
        self.reload()
        self.w.fields = self.keys.text()

    def reload(self):
        try:
            self.names = names_from(self.keys.text())
        except ValueError as e:
            error(self, e)
            return
        self.grid.setColumnCount(1 + len(self.names))
        self.grid.setRowCount(len(self.items))
        self.grid.setHorizontalHeaderLabels(["来源"] + self.names)
        for i, it in enumerate(self.items):
            cells = extract(it.result["text"], self.names)
            for j, v in enumerate([it.label] + list(cells.values())):
                self.grid.setItem(i, j, QTableWidgetItem(v))
        self.grid.resizeColumnsToContents()
        for j in range(self.grid.columnCount()):
            self.grid.setColumnWidth(j, max(120, min(275, self.grid.columnWidth(j) + 12)))
        self.output.setEnabled(bool(self.names))

    def store(self):
        name, ok = QInputDialog.getText(self, "保存提取模板", "模板名称")
        if not ok:
            return
        name = name.strip()
        if not name or not self.keys.text().strip() or name in SCENES or len(name) > 35:
            return error(self, "需要非空字段，模板名称须为 1 至 35 字且不能与内置模板重名。")
        d = self.w.library
        if (
            name in d.data["scenes"]
            and QMessageBox.question(self, "更新模板", "覆盖同名模板？") != QMessageBox.Yes
        ):
            return
        d.data["scenes"][name] = self.keys.text()
        d.save()
        if self.scene.findText(name) < 0:
            self.scene.addItem(name)
        self.scene.setCurrentText(name)


def verify_models(stop):
    import hashlib

    hashes = json.loads(Path(__file__).with_name("model-checks.json").read_text(encoding="utf8"))
    sources = {p.name: p for p in ai.ocr_files()}
    count = 0
    for key, expected in hashes.items():
        if stop.is_set():
            return "已停止校验"
        if key in sources:
            src = sources[key]
            if not src.is_file():
                return "请重新安装 rapidocr-onnxruntime，缺少 " + key
        else:
            src = ai.MODELS / key
            if not src.is_file():
                continue
        with src.open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != expected:
                return "与参考版本不同 · " + key
        count += 1
    return f"{count} 个文件符合参考版本。未校验视觉模型和自备运行库。"


class EnginePanel(QDialog):
    def __init__(self, w):
        super().__init__(w)
        self.w = w
        col = entry(
            self, "本地模型", "文字识别、翻译和修复都在本机 CPU 上执行。不同模型按需加载。", (690, 536)
        )
        self.mode = QComboBox()
        self.mode.addItems(list(ai.OCR_PROFILES.values()))
        self.mode.setCurrentIndex(list(ai.OCR_PROFILES).index(core.PROFILE))
        add(col, add(horizontal(), txt("识别模式", 14, INK, True), 0, self.mode))
        self.rows = []
        for i in range(5):
            box = panel("white", LINE, 9)
            one = horizontal(box, 8, (14, 8, 14, 8))
            a, b, c = txt("", 13, INK, True), txt("", 12, GRAY), txt("", 12, "#128370")
            add(one, a, b, 0, c)
            self.rows.append((a, b, c))
            col.addWidget(box)
        self.folder = QLineEdit(w.vl_folder)
        self.folder.setPlaceholderText("默认读取 models/vision 下的 PaddleOCR-VL 1.5")
        self.folder.textChanged.connect(self.refresh)
        row = horizontal()
        row.addWidget(self.folder, 1)
        add(row, act("选择 GGUF 目录", self.browse), act("恢复默认", self.folder.clear))
        add(
            col,
            row,
            hint(
                "精读模式适合小字号和较浅的文字。更换视觉模型目录时，需同时包含原版模型和对应的 mmproj 文件。"
            ),
        )
        self.msg = hint("")
        col.addWidget(self.msg)
        self.checkbtn = act("校验 OCR、翻译和修复模型", self.verify, "soft")
        self.work = None
        add(
            col,
            add(
                horizontal(),
                act("释放空闲模型", self.release),
                self.checkbtn,
                0,
                act("取消", self.reject),
                act("应用设置", self.apply, "primary"),
            ),
        )
        self.refresh()

    def refresh(self):
        path = self.folder.text().strip()
        if path.startswith(("\\\\", "//")):
            self.msg.setText("请使用本机模型目录。")
            return
        self.msg.setText("")
        for parts, (name, usage, exists, size) in zip(self.rows, ai.model_info(path)):
            parts[0].setText(name)
            parts[1].setText(usage)
            parts[2].setText(("可用   " + str(size) + " MB") if exists else "没有找到文件")

    def verify(self):
        if self.work:
            return
        self.msg.setText("正在校验已安装的模型文件…")
        self.checkbtn.setEnabled(False)
        self.work = Worker(verify_models)
        self.work.ready.connect(lambda pair: self.msg.setText(pair[1]))
        self.work.finished.connect(self.checked)
        self.work.start()

    def checked(self):
        self.work.deleteLater()
        self.work = None
        self.checkbtn.setEnabled(True)

    def done(self, result):
        if self.work:
            self.work.stop.set()
            self.msg.setText("正在结束校验，请稍候。")
            return
        super().done(result)

    def browse(self):
        val = QFileDialog.getExistingDirectory(
            self, "选择模型目录", self.folder.text() or str(ai.VISION)
        )
        if val:
            self.folder.setText(val)

    def release(self):
        if self.w.job or self.w.extra or self.w.local:
            return self.msg.setText("请先等任务完成并关闭本机 API。")
        ai.unload()
        self.msg.setText("已释放识别、翻译和擦除模型，下次使用时自动加载。")

    def apply(self):
        path = self.folder.text().strip()
        if path.startswith(("\\\\", "//")) or (path and not Path(path).is_absolute()):
            return self.msg.setText("请选择本机绝对路径。")
        if path and not all(f.is_file() for f in ai.vision_paths(path)):
            return self.msg.setText("找不到匹配的模型与投影文件。")
        if self.work:
            return self.msg.setText("请等待校验完成。")
        self.w.vl_folder = path
        core.set_profile(list(ai.OCR_PROFILES)[self.mode.currentIndex()])
        if not self.w.test:
            settings().setValue("profile", core.PROFILE)
            settings().setValue("vl_folder", path)
        self.w.footer.setText(ai.OCR_PROFILES[core.PROFILE] + "  ·  CPU")
        self.accept()


class ApiPanel(QDialog):
    def __init__(self, w):
        super().__init__(w)
        self.w = w
        col = entry(
            self,
            "本机 API",
            "只监听 127.0.0.1，需要本次生成的令牌。服务关闭或退出拾字后令牌失效。",
            (620, 480),
        )
        self.port = QSpinBox()
        self.port.setRange(0, 65535)
        self.port.setValue(0)
        self.port.setSpecialValueText("自动")
        self.port.setMinimumWidth(115)
        self.toggle = act("启动服务", self.switch, "primary")
        self.status = txt("", 14, INK, True)
        add(col, add(horizontal(), self.status, 0, hint("端口"), self.port, self.toggle))
        self.token = QLineEdit()
        self.token.setReadOnly(True)
        self.token.setEchoMode(QLineEdit.Password)
        self.token.setPlaceholderText("启动后生成本次令牌")
        self.copy = act("复制令牌", self.copy_key, "soft", "copy")
        add(col, add(horizontal(), self.token, self.copy))
        self.desc = card_text()
        self.desc.setReadOnly(True)
        col.addWidget(self.desc, 1)
        self.msg = hint("请求只接受内存中的图片或文字，不提供远程网址和本机文件路径读取。")
        add(col, self.msg, add(horizontal(), 0, act("完成", self.accept)))
        self.refresh()

    def copy_key(self):
        if self.w.local:
            self.w.suppress_history = True
            QApplication.clipboard().setText(self.w.local.secret)
            self.w.suppress_history = False
            self.msg.setText("令牌已复制，请勿发送给他人。")

    def refresh(self):
        service = self.w.local
        self.port.setEnabled(not service)
        if service:
            self.port.setValue(service.port)
        self.token.setText(service.secret if service else "")
        self.copy.setEnabled(bool(service))
        self.toggle.setText("停止服务" if service else "启动服务")
        self.status.setText("本机服务运行中" if service else "服务未启动")
        endpoint = "http://127.0.0.1:" + str(service.port if service else "端口")
        self.desc.setPlainText(
            endpoint
            + '\n\nAuthorization: Bearer <本次令牌>\nContent-Type: application/json\n\nGET  /v1/health    查询状态\n\nPOST  /v1/ocr    识别 PNG / JPEG / WebP / BMP\n{"image":"图片的 Base64","fields":"日期，合计"}\n\nPOST  /v1/extract    从文字提取指定字段\n{"text":"报价编号：SZ-21","fields":"报价编号"}\n\n请求体上限 16 MB，图片上限 1600 万像素。'
        )

    def switch(self):
        try:
            if self.w.local:
                self.w.local.close()
                self.w.local = None
            else:
                self.w.local = LocalAPI(self.port.value())
            self.w.api_btn.setText("API 运行中" if self.w.local else "本机 API")
            self.refresh()
        except OSError:
            error(self, "端口无法使用，请更换端口或选择自动。")


class Workflow(QDialog):
    def __init__(self, w):
        super().__init__(w)
        self.w = w
        self.lib = w.library
        col = entry(
            self,
            "工作流与插件",
            "把常用操作排成顺序。可以处理当前页，也能在以后每次识别完成时自动执行。",
            (796, 580),
        )
        self.choice = QComboBox()
        self.choice.addItems(list(self.lib.data["flows"]))
        self.choice.currentTextChanged.connect(self.load)
        self.auto = QCheckBox("识别后自动执行")
        self.name = QLineEdit()
        self.name.setPlaceholderText("新流程名称")
        head = horizontal()
        add(head, txt("已存流程", 13, GRAY), self.choice, self.name, self.auto)
        col.addLayout(head)
        middle = horizontal(None, 10)
        self.steps = QListWidget()
        self.steps.setDragDropMode(QAbstractItemView.InternalMove)
        self.steps.setDefaultDropAction(Qt.MoveAction)
        self.steps.setStyleSheet(
            "QListWidget{background:white;border:1px solid #e2e6ef;border-radius:9px;} QListWidget::item{padding:7px;}"
        )
        self.source = QComboBox()
        self.fill()
        self.source.setMinimumWidth(175)
        left = vertical(None, 8)
        add(left, add(horizontal(), self.source, act("添加", self.plus, "soft")))
        left.addWidget(self.steps, 1)
        add(
            left,
            add(
                horizontal(),
                act("移除", self.remove),
                act("清空", self.steps.clear),
                0,
                act("管理插件", self.plugins),
            ),
        )
        right = vertical()
        self.preview = card_text()
        self.preview.setReadOnly(True)
        self.preview.setPlaceholderText("打开一张已识别的图片，点击“运行预览”检查处理后的文字。")
        add(right, txt("结果预览", 14, INK, True))
        right.addWidget(self.preview, 1)
        self.run = act("运行预览", self.try_steps, "soft", "right")
        self.apply_result = act("存入处理结果", self.apply, "line")
        self.apply_result.setEnabled(False)
        add(right, add(horizontal(), self.run, self.apply_result))
        middle.addLayout(left, 4)
        middle.addLayout(right, 6)
        col.addLayout(middle, 1)
        self.msg = hint("")
        add(
            col,
            self.msg,
            add(
                horizontal(),
                act("删除流程", self.delete),
                0,
                act("关闭", self.reject),
                act("保存流程", self.save, "primary", "save"),
            ),
        )
        self.task = None
        self.load(self.choice.currentText())

    def fill(self):
        self.source.clear()
        self.source.addItems(self.lib.operations())

    def load(self, key):
        self.name.setText(key)
        self.steps.clear()
        self.steps.addItems(self.lib.data["flows"].get(key, []))
        self.auto.setChecked(bool(key) and key == self.lib.data["auto"])
        self.preview.clear()
        self.apply_result.setEnabled(False)
        self.status()

    def status(self):
        self.msg.setText(
            "自动执行  ·  "
            + (self.lib.data["auto"] or "关闭")
            + "     可拖动列表重排步骤。结果保存在“处理”页，原文字保持不变。"
        )

    def plus(self):
        if self.steps.count() < 16:
            self.steps.addItem(self.source.currentText())

    def remove(self):
        if self.steps.currentRow() >= 0:
            self.steps.takeItem(self.steps.currentRow())

    def plugins(self):
        Plugins(self.w).exec()
        self.fill()

    def operations(self):
        return [self.steps.item(i).text() for i in range(self.steps.count())]

    def save(self):
        name = self.name.text().strip()
        ops = self.operations()
        if not name or len(name) > 36 or not ops or any(k not in self.lib.operations() for k in ops):
            return error(self, "请填写有效名称并添加有效步骤。")
        self.lib.data["flows"][name] = ops
        if self.auto.isChecked():
            self.lib.data["auto"] = name
        elif self.lib.data["auto"] == name:
            self.lib.data["auto"] = ""
        self.lib.save()
        if self.choice.findText(name) < 0:
            self.choice.addItem(name)
        self.choice.setCurrentText(name)
        self.status()
        self.msg.setText("已保存  ·  " + self.msg.text())

    def delete(self):
        key = self.choice.currentText()
        if key and QMessageBox.question(self, "删除流程", "确认删除“" + key + "”？") == QMessageBox.Yes:
            self.lib.data["flows"].pop(key, None)
            if self.lib.data["auto"] == key:
                self.lib.data["auto"] = ""
            self.lib.save()
            self.choice.removeItem(self.choice.currentIndex())

    def try_steps(self):
        it = self.w.desk.item
        if not it or not it.result.get("text") or self.w.pages.currentIndex() != 1:
            return error(self, "请先选择已完成的识别结果。")
        ops = self.operations()
        self.run.setEnabled(False)
        self.apply_result.setEnabled(False)
        self.task = Worker(lambda stop: self.lib.apply(ops, it.result["text"], it.result["table"]))
        self.target = it
        self.task.ready.connect(self.got)
        self.task.finished.connect(self.release)
        self.task.start()

    def got(self, res):
        ok, value = res
        self.preview.setPlainText(value)
        self.apply_result.setEnabled(ok)

    def release(self):
        self.task.deleteLater()
        self.task = None
        self.run.setEnabled(True)

    def apply(self):
        self.w.set_result(self.target, self.preview.toPlainText())
        self.accept()

    def done(self, n):
        if self.task:
            self.msg.setText("正在处理，请稍候。")
            return
        super().done(n)


class Plugins(QDialog):
    def __init__(self, w):
        super().__init__(w)
        self.lib = w.library
        col = entry(
            self,
            "文字插件",
            "QuickJS 只提供文字和表格数据，不开放文件、网络和系统调用。每次运行有时间与内存限制。",
            (682, 536),
        )
        self.choice = QComboBox()
        self.choice.addItems(list(self.lib.data["plugins"]))
        self.choice.currentTextChanged.connect(self.load)
        self.name = QLineEdit()
        self.name.setPlaceholderText("插件名")
        add(
            col,
            add(
                horizontal(),
                self.choice,
                self.name,
                act("导入 JS", self.loadfile),
                act("导出 JS", self.savefile),
            ),
        )
        self.editor = card_text()
        self.editor.setFont(QFont("Consolas", 11))
        col.addWidget(self.editor, 1)
        self.info = hint("函数 transform(text, table) 需返回文本。保存后在流程里添加对应插件。")
        add(
            col,
            self.info,
            add(
                horizontal(),
                act("删除", self.delete),
                act("新建", lambda: self.load("")),
                0,
                act("关闭", self.reject),
                act("测试并保存", self.install, "primary"),
            ),
        )
        self.load(self.choice.currentText())

    def load(self, name):
        self.name.setText(name)
        self.editor.setPlainText(self.lib.data["plugins"].get(name, DEFAULT_JS))

    def loadfile(self):
        f = QFileDialog.getOpenFileName(self, "导入纯文本插件", "", "JavaScript (*.js)")[0]
        if f:
            try:
                if Path(f).stat().st_size > 100000:
                    raise ValueError("文件超过 100 KB")
                self.name.setText(Path(f).stem)
                self.editor.setPlainText(Path(f).read_text(encoding="utf-8-sig"))
            except Exception as e:
                error(self, e)

    def savefile(self):
        f = QFileDialog.getSaveFileName(self, "导出插件", "transform.js", "JavaScript (*.js)")[0]
        if f:
            try:
                Path(f).write_text(self.editor.toPlainText(), encoding="utf8")
            except Exception as e:
                error(self, e)

    def install(self):
        name = self.name.text().strip()
        try:
            self.lib.plugin(name, self.editor.toPlainText())
            if self.choice.findText(name) < 0:
                self.choice.addItem(name)
            self.choice.setCurrentText(name)
            self.info.setText("已完成样例测试，插件已保存。")
        except Exception as e:
            error(self, e)

    def delete(self):
        key = self.choice.currentText()
        if any("插件 · " + key in ops for ops in self.lib.data["flows"].values()):
            return error(self, "已有流程使用此插件，请先移除对应步骤。")
        if key and QMessageBox.question(self, "移除插件", "是否从拾字移除此插件？") == QMessageBox.Yes:
            self.lib.data["plugins"].pop(key, None)
            self.lib.save()
            self.choice.removeItem(self.choice.currentIndex())


class History(QDialog):
    def __init__(self, w):
        super().__init__(w)
        self.w = w
        col = entry(
            self,
            "剪贴板历史",
            "默认关闭。仅在开启后收集新复制的文字、图片和本地文件列表。内容只保存在内存，关闭记录或退出即清空。",
            (695, 476),
        )
        self.enable = QCheckBox("本次运行记录剪贴板")
        self.enable.setChecked(w.track_clip)
        self.enable.toggled.connect(self.toggle)
        self.find = QLineEdit()
        self.find.setPlaceholderText("搜索文字或文件名")
        self.find.textChanged.connect(self.refresh)
        add(col, add(horizontal(), self.enable, self.find, act("清空记录", self.clear)))
        self.list = QListWidget()
        self.list.setIconSize(QSize(56, 38))
        self.list.setStyleSheet(
            "QListWidget{background:white;border-radius:10px;} QListWidget::item{padding:7px;}"
        )
        self.list.itemDoubleClicked.connect(lambda *_: self.take("copy"))
        col.addWidget(self.list, 1)
        self.msg = hint("")
        add(
            col,
            self.msg,
            add(
                horizontal(),
                act("置顶贴图", lambda: self.take("pin")),
                act("导入识别", lambda: self.take("ocr")),
                0,
                act("完成", self.accept),
                act("复制选中项", lambda: self.take("copy"), "primary"),
            ),
        )
        self.refresh()

    def clear(self):
        self.w.clips.clear()
        self.refresh()

    def toggle(self, v):
        self.w.track_clip = v
        if not v:
            self.clear()
        self.refresh()

    def refresh(self, *_):
        self.list.clear()
        for i, (kind, val) in enumerate(self.w.clips):
            title = {"image": "图片", "files": "本地文件", "text": "文字"}[kind]
            s = (
                f"{val.width()} × {val.height()}"
                if kind == "image"
                else (
                    " · ".join(Path(p).name for p in val) if kind == "files" else " ".join(val.split())
                )
            )
            if self.find.text().lower() not in (title + s).lower():
                continue
            ic = (
                QIcon(QPixmap.fromImage(val.scaled(60, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation)))
                if kind == "image"
                else icon("doc" if kind == "files" else "plain", BLUE)
            )
            row = QListWidgetItem(ic, title + "     " + s[:160])
            row.setData(Qt.UserRole, i)
            self.list.addItem(row)
        self.msg.setText(
            f"共 {self.list.count()} 项，最多保留最近 40 项。"
            if self.w.track_clip
            else "记录尚未开启。开启时请留意密码和其他敏感信息。"
        )
        if self.list.count():
            self.list.setCurrentRow(0)

    def take(self, how):
        row = self.list.currentItem()
        if not row:
            return
        kind, val = self.w.clips[row.data(Qt.UserRole)]
        if how == "copy":
            if kind == "image":
                QApplication.clipboard().setImage(val)
            elif kind == "files":
                mime = QMimeData()
                mime.setUrls([QUrl.fromLocalFile(x) for x in val])
                QApplication.clipboard().setMimeData(mime)
            else:
                QApplication.clipboard().setText(val)
            self.msg.setText("已复制")
            return
        if how == "ocr" and kind == "files":
            self.accept()
            self.w.import_files(val)
            return
        if kind != "image":
            label = ("\n".join(val) if kind == "files" else val)[:3000]
            f = font(18)
            box = QFontMetrics(f).boundingRect(QRect(0, 0, 700, 4096), Qt.TextWrapAnywhere, label)
            im = QImage(
                min(748, max(180, box.width() + 48)), min(4096, box.height() + 48), QImage.Format_RGB32
            )
            im.fill(Qt.white)
            p = QPainter(im)
            p.setPen(QColor(INK))
            p.setFont(f)
            p.drawText(im.rect().adjusted(24, 24, -24, -24), Qt.TextWrapAnywhere, label)
            p.end()
        else:
            im = val
        self.accept()
        if how == "pin":
            self.w.open_pin(im, [])
        else:
            self.w.new_image("剪贴板", im)


class RepairCanvas(QWidget):
    def __init__(self, im):
        super().__init__()
        self.setMinimumSize(340, 245)
        self.setMouseTracking(True)
        self.setCursor(Qt.CrossCursor)
        self.original = im
        self.current = im
        self.brush = 26
        self.kind = "画笔"
        self.down = None
        self.last = None
        self.compare = False
        self.undo = []
        self.redo = []
        self.clear()

    def rect_pic(self):
        size = self.current.size().scaled(self.size() - QSize(14, 14), Qt.KeepAspectRatio)
        return QRect(
            (self.width() - size.width()) // 2,
            (self.height() - size.height()) // 2,
            size.width(),
            size.height(),
        )

    def pxy(self, pt):
        r = self.rect_pic()
        return QPoint(
            max(
                0,
                min(self.current.width() - 1, int((pt.x() - r.x()) * self.current.width() / r.width())),
            ),
            max(
                0,
                min(
                    self.current.height() - 1, int((pt.y() - r.y()) * self.current.height() / r.height())
                ),
            ),
        )

    def clear(self):
        self.mask = QImage(self.original.size(), QImage.Format_ARGB32_Premultiplied)
        self.mask.fill(Qt.transparent)
        self.down = None
        self.update()

    def stroke(self, a, b):
        p = QPainter(self.mask)
        p.setPen(QPen(QColor("#ee4565"), self.brush, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawLine(a, b)
        if a == b:
            p.drawPoint(a)
        p.end()
        self.update()

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        self.down = self.last = self.pxy(e.position())
        if self.kind == "画笔":
            self.stroke(self.down, self.down)

    def mouseMoveEvent(self, e):
        if self.down is not None:
            pt = self.pxy(e.position())
            if self.kind == "画笔":
                self.stroke(self.last, pt)
            self.last = pt
            self.update()

    def mouseReleaseEvent(self, e):
        if self.down is None:
            return
        pt = self.pxy(e.position())
        if self.kind == "框选":
            p = QPainter(self.mask)
            p.fillRect(inclusive_rect(self.down, pt), QColor("#ee4565"))
            p.end()
        else:
            self.stroke(self.last, pt)
        self.down = None
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        r = self.rect_pic()
        p.fillRect(self.rect(), QColor("#e5e9f3"))
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawImage(r, self.original if self.compare else self.current)
        if not self.compare:
            p.setOpacity(0.52)
            p.drawImage(r, self.mask)
            if self.down is not None and self.kind == "框选":
                p.translate(r.topLeft())
                p.scale(r.width() / self.current.width(), r.height() / self.current.height())
                p.fillRect(inclusive_rect(self.down, self.last), QColor("#ee4565"))
        p.end()

    def to_mask(self):
        m = self.mask.convertToFormat(QImage.Format_RGBA8888)
        return Image.frombytes("RGBA", (m.width(), m.height()), bytes(m.constBits())).getchannel("A")

    def commit(self, image):
        self.undo.append(self.current)
        self.redo = []
        while len(self.undo) > 1 and (
            len(self.undo) > 8 or len(self.undo) * self.original.sizeInBytes() > 160000000
        ):
            self.undo.pop(0)
        self.current = image
        self.clear()

    def back(self, forward=False):
        a, b = (self.redo, self.undo) if forward else (self.undo, self.redo)
        if a:
            b.append(self.current)
            self.current = a.pop()
        self.clear()


class Repair(QDialog):
    def __init__(self, w, im):
        super().__init__(w)
        self.w = w
        self.task = None
        col = entry(
            self,
            "智能擦除",
            "涂抹或框选要移除的部分，保留一些周围背景。结果在本地生成，原图会保留。",
            (900, 655),
        )
        self.canvas = RepairCanvas(im)
        self.shape = QComboBox()
        self.shape.addItems(["画笔", "框选"])
        self.shape.currentTextChanged.connect(lambda t: setattr(self.canvas, "kind", t))
        self.sizebar = QSlider(Qt.Horizontal)
        self.sizebar.setRange(4, 150)
        self.sizebar.setValue(26)
        self.sizebar.setMaximumWidth(140)
        self.sizebar.valueChanged.connect(lambda v: setattr(self.canvas, "brush", v))
        self.method = QComboBox()
        self.method.addItems(["AI 修复 · MI-GAN", "快速修复 · 本地插值"])
        if not (ai.MODELS / "migan.onnx").is_file():
            self.method.setCurrentIndex(1)
        comp = act("按住对比", None)
        comp.pressed.connect(lambda: self.compare(True))
        comp.released.connect(lambda: self.compare(False))
        top = add(
            horizontal(),
            self.shape,
            hint("笔刷"),
            self.sizebar,
            act("清空涂抹", self.canvas.clear),
            0,
            act("撤销", self.canvas.back),
            act("重做", lambda: self.canvas.back(True)),
            comp,
        )
        col.addLayout(top)
        col.addWidget(self.canvas, 1)
        self.msg = hint("")
        self.run = act("开始擦除", self.repair, "primary", "eraser")
        self.actions = QWidget()
        add(
            horizontal(self.actions),
            self.method,
            self.run,
            0,
            act("另存图片", lambda: w.save_image(self.canvas.current)),
            act("用于识别", self.accept, "soft"),
        )
        add(col, self.msg, self.actions)

    def compare(self, state):
        self.canvas.compare = state
        self.canvas.update()

    def repair(self):
        if self.task:
            return
        m = self.canvas.to_mask()
        if not m.getbbox():
            self.msg.setText("请先涂抹或框选图片中的区域。")
            return
        im = pil(self.canvas.current)
        mode = "migan" if self.method.currentIndex() == 0 else "fast"
        self.task = Worker(lambda stop: ai.erase(im, m, mode))
        self.task.ready.connect(self.receive)
        self.task.finished.connect(self.release)
        self.actions.setEnabled(False)
        self.canvas.setEnabled(False)
        self.msg.setText("正在本地修复…")
        self.task.start()

    def receive(self, pair):
        good, result = pair
        if good:
            self.canvas.commit(qimage(result))
        self.msg.setText("修复完成，按住对比可查看原图。" if good else result)

    def release(self):
        self.task.deleteLater()
        self.task = None
        self.actions.setEnabled(True)
        self.canvas.setEnabled(True)

    def done(self, n):
        if not self.task:
            super().done(n)


class ImageTranslation(QDialog):
    def __init__(self, w, item, original, translated, lines):
        super().__init__(w)
        self.w = w
        self.it = item
        self.orig = original
        self.image = translated
        self.lines = lines
        content = entry(
            self,
            "图片原位翻译",
            "本地译文按原识别框排版。滚轮放大可校对细节，切换原文可以检查数字和专有名词。",
            (895, 623),
        )
        self.v = Canvas()
        content.addWidget(self.v, 1)
        self.toggle = act("查看原图", self.switch, "soft")
        self.display = True
        self.show_image()
        add(
            content,
            add(
                horizontal(),
                self.toggle,
                act("置顶译图", lambda: w.open_pin(self.image, [])),
                act("复制译图", lambda: QApplication.clipboard().setImage(self.image)),
                0,
                act("保存译图", lambda: w.save_image(self.image)),
                act("保留译文", self.accept, "primary"),
            ),
        )

    def switch(self):
        self.display = not self.display
        self.show_image()

    def show_image(self):
        res = self.it.result
        boxes = (
            [b[:4] + [text] + b[5:] for b, text in zip(res["boxes"], self.lines)]
            if self.display
            else res["boxes"]
        )
        zoom, pan = self.v.zoom, self.v.pan
        self.v.load(self.image if self.display else self.orig, boxes)
        self.v.zoom = zoom
        self.v.pan = pan
        self.toggle.setText("查看原图" if self.display else "查看译图")
