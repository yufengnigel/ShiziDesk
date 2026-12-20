from languages import L
import desktop
from language_panel import LanguagePanel
from PySide6.QtGui import Qt, QKeySequence
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QLineEdit,
    QMessageBox,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
)
from ui import GRAY, INK, add, btn, horizontal, line, txt, vertical
from pathlib import Path
import core
import re


def page_numbers(text, count):
    chosen = []
    for part in re.split("[，,、]", text.strip()):
        m = re.fullmatch(r"\s*(\d+)\s*(?:[-~至–]\s*(\d+))?\s*", part)
        if not m:
            raise ValueError(L("请用逗号或短横线指定页码，例如 1, 3-7。"))
        first, last = int(m[1]), int(m[2] or m[1])
        if not 1 <= first <= last <= count:
            raise ValueError(L("请输入 1 到 {0} 之间的递增范围。", count))
        if last - first >= 1000:
            raise ValueError(L("一个批次最多处理 1000 页。"))
        for number in range(first, last + 1):
            if number not in chosen:
                chosen.append(number)
            if len(chosen) > 1000:
                raise ValueError(L("一个批次最多处理 1000 页。"))
    return chosen


class PdfPages(QDialog):
    def __init__(self, w, path, count):
        super().__init__(w)
        self.setWindowTitle(L("选择 PDF 页码"))
        self.resize(495, 240)
        self.count = count
        self.single = False
        self.chosen = None
        col = vertical(self, 14, 22)
        title = txt(L("识别哪些页面？"), 18, INK, True)
        filename = txt("", 13, GRAY)
        filename.setText(
            filename.fontMetrics().elidedText(Path(path).name, Qt.ElideMiddle, 330)
            + L("   ·   共 {0} 页", count)
        )
        self.spin = QSpinBox()
        self.spin.setRange(1, count)
        self.spin.setPrefix(L("第 "))
        self.spin.setSuffix(L(" 页"))
        self.spin.setMinimumWidth(120)
        here = btn(L("仅识别这一页"), fn=self.page, role="line")
        allpages = btn(L("识别全部页面"), fn=self.accept, role="primary")
        hint = txt(L("全部页面将加入批量队列，等待本机资源可用后逐页处理。"), 12, GRAY)
        self.range = QLineEdit()
        self.range.setPlaceholderText(L("指定页码，例如 1, 3-5, 8"))
        self.note = txt("", 12, "#be472b")
        self.range.returnPressed.connect(self.pick)
        pick = btn(L("识别所选页"), fn=self.pick, role="soft")
        for b in [pick, allpages, here]:
            b.setAutoDefault(False)
        allpages.setEnabled(count <= 1000)
        add(
            col,
            title,
            filename,
            add(horizontal(), self.spin, here, 0),
            add(horizontal(), self.range, pick),
            self.note,
            hint,
            add(horizontal(), 0, btn(L("取消"), fn=self.reject), allpages),
        )

    def pick(self):
        try:
            self.chosen = page_numbers(self.range.text(), self.count)
        except ValueError as e:
            self.note.setText(str(e))
            return
        self.accept()

    def page(self):
        self.single = True
        self.accept()


class Preferences(QDialog):
    def __init__(self, w):
        super().__init__(w)
        self.setWindowTitle(L("偏好设置"))
        self.setMinimumWidth(570)
        col = vertical(self, 8, 18)
        self.languages = LanguagePanel(w)
        add(col, self.languages, line())
        add(col, txt(L("快捷操作"), 17, INK, True))
        self.hot = QComboBox()
        for key in (
            "Ctrl+Alt+Q",
            "Ctrl+Alt+X",
            "Ctrl+Alt+Shift+X",
            "Ctrl+Alt+S",
            "Ctrl+Shift+F",
            "Alt+F1",
            "F6",
        ):
            label = QKeySequence(key).toString(QKeySequence.NativeText) if desktop.MAC else key
            self.hot.addItem(label, key)
        self.hot.addItem(L("关闭"), "关闭")
        self.hot.setCurrentIndex(max(0, self.hot.findData(w.hot)))
        label = L("全局截图快捷键") if desktop.WINDOWS else L("窗口截图快捷键")
        if desktop.wayland():
            label = L("粘贴截图")
        add(col, add(horizontal(), txt(label), 0, self.hot))
        if w.active_hot != w.hot and w.active_hot != "关闭":
            add(col, txt(L("首选快捷键被占用，本次正在使用 ") + w.active_hot, 12, "#a65617"))
        self.clip = QCheckBox(L("截图识别完成后自动复制文字（二维码须手动复制）"))
        self.clip.setChecked(w.clip)
        self.tray = QCheckBox(L("关闭窗口时最小化到系统托盘"))
        self.tray.setChecked(w.to_tray)
        add(col, self.clip, self.tray, 5, line(), 4, txt(L("AI 翻译与整理"), 17, INK, True))
        sub = txt(L("可选。只在你确认后发送文字，离线识字和表格整理不需要配置。"), 12, GRAY)
        sub.setWordWrap(True)
        self.url = QLineEdit(w.url)
        self.url.setPlaceholderText(L("兼容 OpenAI 的服务地址，含 /v1"))
        self.model = QLineEdit(w.model)
        self.model.setPlaceholderText(L("模型名称"))
        self.token = QLineEdit(w.token)
        self.token.setEchoMode(QLineEdit.Password)
        self.token.setPlaceholderText(L("API 密钥（仅在本次运行中保留，本机服务可留空）"))
        self.warn = txt("", 12, "#b84738")
        add(col, sub, self.url, self.model, self.token, self.warn)
        add(
            col,
            add(
                horizontal(),
                txt(L("映字舟 OCR   2.3.1   ·   {0}", desktop.system_label()), 11, GRAY),
                0,
                btn(L("取消"), fn=self.reject, role="line"),
                btn(L("保存设置"), fn=self.check, role="primary"),
            ),
        )

    def done(self, result):
        if self.languages.worker:
            self.languages.worker.stop.set()
            return
        super().done(result)

    def check(self):
        if not self.languages.valid():
            return
        from urllib.parse import urlparse

        try:
            parsed = urlparse(self.url.text().strip())
            if self.url.text().strip() and (
                not parsed.hostname
                or parsed.username
                or parsed.password
                or parsed.query
                or parsed.fragment
                or not (
                    parsed.scheme == "https"
                    or parsed.scheme == "http"
                    and parsed.hostname in ("localhost", "127.0.0.1", "::1")
                )
            ):
                raise ValueError()
        except ValueError:
            self.warn.setText(L("仅限 HTTPS 或本机地址，请将密钥单独填写。"))
            return
        self.accept()


class Extract(QDialog):
    def __init__(self, w, items):
        super().__init__(w)
        self.setWindowTitle(L("按字段汇总"))
        self.resize(770, 488)
        self.items = items
        form_layout = vertical(self, 12, 20)
        self.keys = QLineEdit()
        self.keys.setPlaceholderText(L("例如  姓名，电话，地址"))
        self.keys.setText(w.fields)
        self.grid = QTableWidget()
        self.grid.setAlternatingRowColors(True)
        self.grid.verticalHeader().setDefaultSectionSize(37)
        add(
            form_layout,
            txt(L("从本次会话提取字段"), 18, INK, True),
            txt(
                L(
                    "按“字段名：内容”或“字段名  内容”匹配，多个字段用逗号分隔。未匹配的单元格留空，可直接双击修改。"
                ),
                12,
                GRAY,
            ),
        )
        a = horizontal()
        a.addWidget(self.keys, 1)
        a.addWidget(btn(L("重新提取"), "refresh", self.reload, "soft"))
        form_layout.addLayout(a)
        form_layout.addWidget(self.grid, 1)
        self.output = btn(L("保存 Excel"), "save", self.write, "primary")
        add(
            form_layout,
            add(
                horizontal(),
                txt(L("共 {0} 项  ·  修改字段后请重新提取", len(items)), 12, GRAY),
                0,
                btn(L("取消"), fn=self.reject, role="line"),
                self.output,
            ),
        )
        self.keys.textChanged.connect(lambda: self.output.setEnabled(False))
        self.keys.returnPressed.connect(self.reload)
        self.reload()

    def reload(self):
        self.names = list(
            dict.fromkeys(filter(None, (v.strip() for v in re.split("[，,、；;]", self.keys.text()))))
        )[:48]
        self.grid.setColumnCount(1 + len(self.names))
        self.grid.setRowCount(len(self.items))
        self.grid.setHorizontalHeaderLabels([L("来源")] + self.names)
        for i, it in enumerate(self.items):
            for j, v in enumerate([it.label] + core.fields(it.result["text"], self.names)):
                self.grid.setItem(i, j, QTableWidgetItem(v))
        self.grid.resizeColumnsToContents()
        for j in range(self.grid.columnCount()):
            self.grid.setColumnWidth(j, max(130, min(self.grid.columnWidth(j) + 15, 290)))
        self.output.setEnabled(bool(self.names))

    def write(self):
        path = QFileDialog.getSaveFileName(
            self, L("汇总为 Excel"), L("字段汇总.xlsx"), "Excel (*.xlsx)"
        )[0]
        if not path:
            return
        data = [[L("来源")] + self.names] + [
            [self.grid.item(i, j).text() for j in range(self.grid.columnCount())]
            for i in range(self.grid.rowCount())
        ]
        try:
            self.parent().guard_path(path, [".xlsx"])
            core.write_book(path, [(L("提取结果"), data)])
            self.parent().fields = self.keys.text()
            self.accept()
            self.parent().say(L("已保存字段汇总表"))
        except Exception as e:
            QMessageBox.warning(self, L("保存失败"), str(e)[:128])
