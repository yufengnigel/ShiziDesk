from languages import L
from PySide6.QtCore import QEvent
from PySide6.QtGui import QIcon, QColor, QImage, QKeySequence, QTextCursor, Qt
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QLabel,
    QLineEdit,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)
from ui import BLUE, GRAY, INK, LINE, add, btn, font, horizontal, icon, line, panel, svg, txt, vertical
from view import Canvas
import re


class Start(QWidget):
    def __init__(self, w):
        super().__init__()
        layout = vertical(self, 15, (24, 12, 24, 14))
        layout.addStretch()
        hero = panel("white", "#e0e4f2", 19)
        hero.setMinimumHeight(278)
        hero.setMaximumHeight(440)
        h = vertical(hero, 9, (15, 16, 15, 22))
        h.addStretch(1)
        art = QLabel()
        art.setAlignment(Qt.AlignCenter)
        art.setPixmap(
            svg(
                """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 150 150">
        <circle cx="74" cy="76" r="65" fill="#f3f2ff"/>
        <path d="M24 54L69 20L112 50L115 103L70 123L27 94Z" fill="#e4e1fc"/>
        <g transform="rotate(11,78,72)"><rect x="49" y="28" rx="9" width="68" height="89" fill="#988bfb"/></g>
        <g transform="rotate(-9,72,72)"><rect x="35" y="32" rx="8" width="76" height="93" fill="#3522ac" opacity=".14"/>
        <rect x="35" y="27" rx="8" width="76" height="93" stroke="#c7c3f8" fill="white" stroke-width="1.5"/>
        <path d="M49 42H71M60 42V62M55 62H65" fill="none" stroke="#5247da" stroke-width="4.4" stroke-linecap="round"/>
        <path d="M80 45H98M80 57H98M49 75H98M49 87H84M49 99H71" stroke="#bbb8f3" stroke-width="5" stroke-linecap="round"/></g>
        <path d="M22 54V40H35M116 40H129V54M22 93V108H35M129 93V108H116" fill="none" stroke="#5349e1" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
        <rect x="15" y="69" width="118" height="7" fill="#0f9488" opacity=".15" rx="4"/>
        <path d="M18 71H131" stroke="#11b69c" stroke-width="3" stroke-linecap="round"/>
        <path d="M119 13L122 21L130 24L122 27L119 35L116 27L108 24L116 21Z" fill="#8973f3"/>
        <circle cx="19" cy="116" r="3" fill="#15c2a7"/></svg>""",
                118,
            )
        )
        title = txt(L("把图片里的文字变成可编辑的内容"), 21, INK, True)
        hint = txt(L("拖入图片或 PDF，也可以直接粘贴剪贴板中的图片"), 14, GRAY)
        for part in (title, hint):
            part.setAlignment(Qt.AlignCenter)
        act = add(
            horizontal(None, 12),
            0,
            btn(L(" 选择文件"), "file", w.open_files, "primary", h=41),
            btn(L(" 粘贴图片   Ctrl+V"), "paste", w.paste, "line", h=41),
            0,
        )
        add(h, art, title, hint, 12, act, 0)
        layout.addWidget(hero, 4)
        sample = panel("#efefff", "#dfdefe", 14)
        r = horizontal(sample, 12, (19, 15, 15, 15))
        ic = QLabel()
        ic.setPixmap(icon("table", BLUE, 24).pixmap(24, 24))
        desc = add(
            vertical(None, 5),
            txt(L("试试一张报价单"), 14, "#322980", True),
            txt(L("在原图上选字，或把表格导出为 Excel"), 12, "#69679b"),
        )
        add(r, ic, desc, 0, btn(L("识别示例  →"), None, w.demo, "line", h=36))
        layout.addWidget(sample)
        row = horizontal(None, 11)
        self.quick = []
        for key, caption, detail, action in [
            ("language", L("截图翻译"), L("中英原位互译"), "translate"),
            ("eraser", L("截图擦除"), L("画笔与框选修复"), "erase"),
            ("ai", L("视觉识别"), L("表格、公式与印章"), "vision"),
        ]:
            cell = QPushButton()
            cell.setStyleSheet(
                "QPushButton{border:1px solid #e2e6f1;background:#fbfcff;border-radius:12px;padding:0;} QPushButton:hover{background:#f0efff;border-color:#bbb9fb;} QPushButton:pressed{background:#e5e3ff;}"
            )
            cell.setMinimumHeight(60)
            cell.setCursor(Qt.PointingHandCursor)
            section_layout = horizontal(cell, 10, (12, 5, 11, 5))
            img = QLabel()
            img.setPixmap(icon(key, BLUE, 21).pixmap(21, 21))
            detailrow = add(
                vertical(None, 2), txt(caption, 13, "#354164", True), txt(detail, 11, "#76829b")
            )
            arrow = QLabel()
            arrow.setPixmap(icon("down" if action == "vision" else "next", GRAY, 14).pixmap(14, 14))
            add(section_layout, 0, img, detailrow, 0, arrow)
            for label in cell.findChildren(QLabel):
                label.setAttribute(Qt.WA_TransparentForMouseEvents)
            cell.setAccessibleName(caption)
            if action == "vision":
                import intelligence

                menu = QMenu(cell)
                for task in intelligence.VISION_TASKS:
                    menu.addAction(
                        L("截图 · ") + L(task), lambda checked=False, k=task: w.capture("vl-" + k)
                    )
                cell.setMenu(menu)
            else:
                cell.clicked.connect(lambda checked=False, k=action: w.capture(k))
            self.quick.append(cell)
            row.addWidget(cell, 1)
        layout.addLayout(row)
        layout.addStretch()


class TaskRow(QWidget):
    def __init__(self, it):
        super().__init__()
        self.item = it
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        section_layout = horizontal(self, 8, (9, 6, 7, 6))
        self.symbol = QLabel()
        self.symbol.setPixmap(
            icon("doc" if it.path.lower().endswith(".pdf") else "image", BLUE).pixmap(18, 18)
        )
        v = vertical(None, 3)
        self.name = txt("", 13, INK, True)
        self.name.setMinimumWidth(0)
        self.name.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.sub = txt(size=11)
        add(v, self.name, self.sub)
        section_layout.addWidget(self.symbol)
        section_layout.addLayout(v, 1)
        self.refresh()

    def refresh(self):
        x = self.item
        self.sub.setText(
            L(x.status)
            + (
                L("  ·  {0} 字", len(x.result["text"]))
                if "text" in x.result and x.result["text"]
                else ""
            )
        )
        c = "#128574" if x.status in ("已完成", "已读出二维码") else "#c74e37" if x.error else "#727d94"
        self.sub.setStyleSheet("color:" + c + ";")

    def resizeEvent(self, e):
        self.name.setText(
            self.name.fontMetrics().elidedText(
                self.item.label, Qt.ElideMiddle, max(60, self.width() - 48)
            )
        )


class Desk(QWidget):
    def __init__(self, w):
        super().__init__()
        self.w = w
        self.item = None
        self.syncing = False
        col = vertical(self, 13, 0)
        self.name = txt("", 17, INK, True)
        self.name.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.name.setMinimumWidth(42)
        self.retry = btn(L("重新识别"), "refresh", w.rerun, "line", h=34)
        self.pin = btn(L("置顶贴图"), "pin", w.pin_current, "line", h=34)
        self.save = btn("", "save", w.save_image, tip=L("保存原图"), h=34)
        self.more = btn("", "close", w.remove_current, tip=L("从会话里移除这项"), h=34)
        head = horizontal(None, 7)
        head.addWidget(self.name, 1)
        add(head, self.retry, self.save, self.pin, self.more)
        col.addLayout(head)
        col.addLayout(w.editing_tools())
        self.split = QSplitter(Qt.Horizontal)
        self.split.setHandleWidth(12)
        self.split.setChildrenCollapsible(False)
        left = panel("white", LINE, 13)
        left.setMinimumWidth(244)
        section_layout = vertical(left, 0, 1)
        self.view = Canvas()
        self.dims = txt("", 11, GRAY)
        self.dims.setMinimumWidth(0)
        self.dims.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.show = btn(L("标出文字"), None, self.toggle_boxes, "soft", h=28)
        self.show.setCheckable(True)
        bar = horizontal(None, 9, (15, 10, 11, 10))
        add(bar, txt(L("原图"), 14, INK, True))
        bar.addWidget(self.dims, 1)
        bar.addWidget(self.show)
        self.scale = txt("100%", 12, GRAY)
        self.scale.setMinimumWidth(46)
        self.scale.setAlignment(Qt.AlignCenter)
        self.view.scaleChanged.connect(self.scale.setText)
        self.view.notice.connect(w.say)
        self.turn = btn("", "rotate", w.rotate, tip=L("顺时针旋转并重新识别"), h=31)
        self.qrbtn = btn(L("扫码"), "qr", w.scan_qr, tip=L("在本机读取二维码，链接不会自动打开"), h=31)
        self.qrbtn.setStyleSheet("QPushButton{padding:0 5px;}")
        bottom = add(
            horizontal(None, 3, (5, 7, 5, 7)),
            self.turn,
            self.qrbtn,
            0,
            btn("", "minus", lambda: self.view.move_zoom(1 / 1.25), tip=L("缩小"), h=31),
            self.scale,
            btn("", "plus", lambda: self.view.move_zoom(1.25), tip=L("放大"), h=31),
            0,
            btn("", "fit", self.view.fit, tip=L("适应窗口"), h=31),
        )
        add(section_layout, bar, line())
        section_layout.addWidget(self.view, 1)
        add(section_layout, bottom)
        self.split.addWidget(left)
        right = panel("white", LINE, 13)
        right.setMinimumWidth(302)
        r = vertical(right, 0, 1)
        tabs = horizontal(None, 3, (10, 8, 10, 8))
        self.tabs = []
        self.group = QButtonGroup(self)
        for i, (title, key) in enumerate(
            [(L("文字"), "plain"), (L("表格"), "table"), (L("处理"), "ai")]
        ):
            b = btn(title, key, lambda n=i: self.switch(n), h=32)
            b.setCheckable(True)
            self.group.addButton(b, i)
            self.tabs.append(b)
            tabs.addWidget(b)
        self.merge = btn(L("合并行"), fn=self.join, tip=L("去掉行末换行，可用 Ctrl+Z 撤销"), h=29)
        add(tabs, 0, self.merge)
        self.editor = QPlainTextEdit()
        self.editor.setFont(font(16))
        self.editor.setStyleSheet("QPlainTextEdit{padding:12px;}")
        self.editor.setPlaceholderText(L("识别结果会显示在这里"))
        self.editor.setLineWrapMode(QPlainTextEdit.WidgetWidth)
        self.editor.textChanged.connect(self.changed)
        self.table = QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(36)
        self.table.itemChanged.connect(self.changed_cell)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.tablemenu)
        self.table.installEventFilter(self)
        self.stack = QStackedWidget()
        self.stack.addWidget(self.editor)
        self.stack.addWidget(self.table)
        self.ai = QPlainTextEdit()
        self.ai.setFont(font(15))
        self.ai.setPlaceholderText(
            L(
                "本地翻译、视觉识别和工作流的结果会显示在这里。上方“调用服务”使用你配置的 AI 接口，发送前需确认。"
            )
        )
        self.ai.setStyleSheet("QPlainTextEdit{padding:9px;}")
        self.ai.textChanged.connect(self.ai_changed)
        ai_page = QWidget()
        ai_l = vertical(ai_page, 7, (10, 10, 10, 6))
        self.ask = btn(L("调用服务"), "ai", w.assist, "soft", h=35)
        self.choice = QComboBox()
        self.choice.addItems(
            [L("翻译为中文"), L("翻译为英文"), L("校对错字"), L("整理成要点"), L("自定义指令")]
        )
        self.prompt = QLineEdit()
        self.prompt.setPlaceholderText(L("输入你希望 AI 完成的任务"))
        self.choice.currentIndexChanged.connect(lambda i: self.prompt.setVisible(i == 4))
        self.prompt.hide()
        slot = horizontal()
        slot.addWidget(self.choice, 1)
        slot.addWidget(self.ask)
        add(ai_l, slot, self.prompt)
        ai_l.addWidget(self.ai, 1)
        self.stack.addWidget(ai_page)
        self.meta = txt("", 11, GRAY)
        self.meta.setWordWrap(True)
        self.meta.setMinimumHeight(20)
        self.exp = btn(L("导出"), "save", w.export_one, "line", h=36)
        self.copybtn = btn(L("复制文字"), "copy", self.copy, "primary", h=36)
        bottom = horizontal(None, 7, (10, 10, 10, 10))
        bottom.addWidget(self.meta, 1)
        add(bottom, self.exp, self.copybtn)
        add(r, tabs, line())
        r.addWidget(self.stack, 1)
        add(r, line(), bottom)
        self.results_pane = right
        self.tab_icons = [b.icon() for b in self.tabs]
        self.compact = None
        right.installEventFilter(self)
        self.split.addWidget(right)
        self.split.setSizes([485, 420])
        self.split.setStretchFactor(0, 1)
        self.split.setStretchFactor(1, 1)
        col.addWidget(self.split, 1)
        self.switch(0)

    def toggle_boxes(self):
        self.view.show_boxes = self.show.isChecked()
        self.view.update()

    def switch(self, n):
        self.tabs[n].setChecked(True)
        self.stack.setCurrentIndex(n)
        qr_only = bool(self.item and self.item.result.get("qr_only"))
        self.merge.setVisible(n == 0 and not qr_only)
        self.copybtn.setText(
            [L("复制内容") if qr_only else L("复制文字"), L("复制表格"), L("复制结果")][n]
        )
        self.refresh_meta()

    def refresh_meta(self):
        t = self.stack.currentIndex()
        s = (
            (L(self.item.result.get("kind", "")) if self.item else "")
            if t == 1
            else L("{0} 字", len(self.content()))
        )
        self.meta.setText(s)
        self.copybtn.setEnabled(bool(self.content().strip()))
        self.exp.setEnabled(bool(self.content().strip()))

    def content(self):
        n = self.stack.currentIndex()
        if n == 2:
            return self.ai.toPlainText()
        if n == 0:
            return self.editor.toPlainText()
        return (
            "\n".join("\t".join(row) for row in self.item.result.get("table", [])) if self.item else ""
        )

    def join(self):
        s = re.sub(r"(?<=[a-zA-Z])\n(?=[a-zA-Z])", " ", self.editor.toPlainText())
        cur = self.editor.textCursor()
        cur.select(QTextCursor.Document)
        cur.insertText(s.replace("\n", ""))
        self.w.say(L("已合并换行，可在文本中按 Ctrl+Z 撤销"))

    def copy(self):
        if not self.content():
            return
        QApplication.clipboard().setText(self.content())
        self.w.say(
            L("已复制表格，可直接粘贴到 Excel")
            if self.stack.currentIndex() == 1
            else L("已复制到剪贴板")
        )

    def eventFilter(self, obj, ev):
        if obj is getattr(self, "results_pane", None) and ev.type() == QEvent.Resize:
            compact = obj.width() < 398
            if compact != self.compact:
                self.compact = compact
                for b, ico in zip(self.tabs, self.tab_icons):
                    b.setIcon(QIcon() if compact else ico)
                for b in [*self.tabs, self.merge, self.copybtn, self.exp]:
                    b.setStyleSheet("QPushButton{padding:0 4px;}" if compact else "")
                for b, key in [(self.copybtn, "copy"), (self.exp, "save")]:
                    b.setIcon(
                        QIcon() if compact else icon(key, "white" if b is self.copybtn else "#45526c")
                    )
        if obj == self.table and ev.type() == QEvent.KeyPress and ev.matches(QKeySequence.Copy):
            idx = self.table.selectedRanges()
            if idx:
                a = idx[0]
                data = self.item.result["table"]
                val = "\n".join(
                    "\t".join(row[a.leftColumn() : a.rightColumn() + 1])
                    for row in data[a.topRow() : a.bottomRow() + 1]
                )
                QApplication.clipboard().setText(val)
                self.w.say(L("已复制选中的单元格"))
            else:
                self.copy()
            return True
        return super().eventFilter(obj, ev)

    def tablemenu(self, pos):
        if not self.item or not self.item.result.get("table"):
            return
        row = self.table.rowAt(pos.y())
        col = self.table.columnAt(pos.x())
        if row < 0 or col < 0:
            return
        menu = QMenu(self)
        grid = self.item.result["table"]

        def modify(kind):
            if kind == "row":
                grid.insert(row + 1, [""] * len(grid[0]))
            if kind == "col":
                for r in grid:
                    r.insert(col + 1, "")
            if kind == "dr" and len(grid) > 1:
                grid.pop(row)
            if kind == "dc" and len(grid[0]) > 1:
                for r in grid:
                    r.pop(col)
            self.fill_grid(grid)

        for label, key in [
            (L("在下方插入行"), "row"),
            (L("在右侧插入列"), "col"),
            (L("删除此行"), "dr"),
            (L("删除此列"), "dc"),
        ]:
            menu.addAction(label, lambda x=False, k=key: modify(k))
        menu.exec(self.table.viewport().mapToGlobal(pos))

    def fill_grid(self, grid):
        self.table.blockSignals(True)
        self.table.clearContents()
        self.table.setRowCount(len(grid))
        self.table.setColumnCount(max([len(r) for r in grid] + [0]))
        for i, row in enumerate(grid):
            row.extend([""] * (self.table.columnCount() - len(row)))
            for j, val in enumerate(row):
                cell = QTableWidgetItem(val)
                if i == 0:
                    cell.setFont(font(13, True))
                    cell.setBackground(QColor("#eeedff"))
                self.table.setItem(i, j, cell)
        self.table.resizeColumnsToContents()
        for j in range(self.table.columnCount()):
            self.table.setColumnWidth(j, min(300, max(70, self.table.columnWidth(j) + 8)))
        self.table.blockSignals(False)

    def changed(self):
        if self.syncing or not self.item:
            return
        self.item.result["text"] = self.editor.toPlainText()
        self.refresh_meta()

    def changed_cell(self, cell):
        if not self.syncing:
            self.item.result["table"][cell.row()][cell.column()] = cell.text()
        self.refresh_meta()

    def ai_changed(self):
        if not self.syncing and self.item:
            self.item.result["ai"] = self.ai.toPlainText()
        self.refresh_meta()

    def load(self, it, reload=False):
        old_tab = self.stack.currentIndex() if reload else 0
        self.syncing = True
        self.item = it
        res = it.result
        self.name.setText(
            self.name.fontMetrics().elidedText(it.label, Qt.ElideMiddle, max(200, self.width() - 400))
        )
        self.name.setToolTip(it.label)
        try:
            im = it.original()
        except Exception:
            im = QImage()
        self.dims.setText(f"{im.width()} × {im.height()}" if not im.isNull() else "")
        has_code = bool(res.get("qr_codes"))
        self.qrbtn.setEnabled(not im.isNull())
        self.show.setVisible(not res.get("qr_only"))
        self.qrbtn.setText(L("二维码") if has_code else L("扫码"))
        self.qrbtn.setProperty("role", "soft" if has_code else "flat")
        self.qrbtn.setIcon(icon("qr", BLUE if has_code else "#45526c"))
        self.qrbtn.style().unpolish(self.qrbtn)
        self.qrbtn.style().polish(self.qrbtn)
        self.tabs[0].setText(L("二维码") if res.get("qr_only") else L("文字"))
        if res.get("qr_only"):
            old_tab = 0
        self.editor.setReadOnly("text" not in res)
        self.editor.setPlaceholderText(
            it.error
            or (
                L("没有识别到文字，可以旋转图片或扩大选区后再试。")
                if "text" in res
                else L(it.status) + "…"
            )
        )
        self.editor.setPlainText(res.get("text", ""))
        self.ai.setPlainText(res.get("ai", ""))
        self.view.load(im, res.get("boxes", []))
        self.fill_grid(res.get("table", []))
        self.syncing = False
        for b in (self.pin, self.save):
            b.setEnabled(not im.isNull())
        self.switch(old_tab)
