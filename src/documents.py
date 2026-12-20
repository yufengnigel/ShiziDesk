"""Reflow OCR blocks into editable documents. Never execute or fetch embedded HTML."""

from languages import L

import re
import statistics
import html
from html.parser import HTMLParser
import core


class TableReader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.row = None
        self.rows = []
        self.cell = False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        if self.row is None:
            return
        if tag in ("th", "td"):
            self.cell = True
            self.row.append("")
        if tag == "br" and self.cell:
            self.row[-1] += "\n"

    def handle_data(self, text):
        if self.cell and self.row is not None:
            self.row[-1] += text

    def handle_endtag(self, tag):
        if tag in ("th", "td"):
            self.cell = False
        if tag == "tr" and self.row is not None:
            self.cell = False
            if self.row:
                self.rows.append(self.row)
            self.row = None


def parse_table(text):
    if not text or len(text) > 500000:
        return []
    grid = []
    if "<fcel>" in text:
        for line in text.split("<nl>"):
            tokens = re.split(r"<(fcel|ecel|lcel|ucel|xcel)>", line)
            if len(tokens) < 3:
                continue
            grid.append(
                [
                    html.unescape(tokens[i + 1].strip()) if tokens[i] == "fcel" else ""
                    for i in range(1, len(tokens), 2)
                ]
            )
    elif re.search("<tr[ >]", text, re.I):
        parser = TableReader()
        parser.feed(text)
        grid = parser.rows
    else:
        for line in text.splitlines():
            s = line.strip()
            if "|" in s:
                row = [v.strip().replace("\\|", "|") for v in re.split(r"(?<!\\)\|", s.strip("|"))]
                if not all(re.fullmatch(":?-{2,}:?", val) for val in row):
                    grid.append(row)
            elif "\t" in line:
                grid.append(line.split("\t"))
    if not grid or not any(any(r) for r in grid):
        return []
    n = max(len(row) for row in grid)
    if len(grid) > 2000 or n > 128 or n * len(grid) > 40000:
        return []
    return [row + [""] * (n - len(row)) for row in grid]


def md_table(grid):
    if not grid:
        return ""
    return "\n".join(
        "| " + " | ".join(v.replace("|", r"\|").replace("\n", "<br>") for v in row) + " |"
        for row in [grid[0], ["---"] * len(grid[0])] + grid[1:]
    )


def columns(rows):
    # Only split when the gutter is clear in at least three rows of prose.
    if len(rows) < 3:
        return None
    left = min(b[0] for row in rows for b in row)
    right = max(b[2] for row in rows for b in row)
    center = (left + right) / 2

    def separate(row):
        return all(b[2] < center or b[0] > center for b in row)

    start = 0
    while start < len(rows) and not separate(rows[start]):
        start += 1
    end = len(rows)
    while end > start and not separate(rows[end - 1]):
        end -= 1
    region = rows[start:end]
    if len(region) < 3 or not all(separate(r) for r in region):
        return None
    if sum(any(b[0] > center for b in r) and any(b[2] < center for b in r) for r in region) < 3:
        return None
    if statistics.median(len(b[4]) for r in region for b in r) < 7:
        return None
    read = []
    for isleft in (True, False):
        for row in region:
            half = [b for b in row if (b[2] < center) == isleft]
            if half:
                read.append(half)
    return rows[:start] + read + rows[end:]


def blocks(result):
    lines = result.get("text", "").splitlines()
    groups = core.rows(result.get("boxes", []))
    cells = result.get("table", [])
    raw = ["  ".join(b[4] for b in row) for row in groups]
    if len(lines) != len(groups) or not groups:
        return [("paragraph", s) for s in lines]

    def h(row):
        return max(b[3] - b[1] for b in row)

    base = statistics.median(h(r) for r in groups)
    start = end = -1
    if result.get("kind") == L("有框表格") and cells:
        bounds = result.get("table_span", [])
        if bounds:
            start, end = bounds
        else:
            eligible = [i for i, r in enumerate(groups) if len(r) >= max(2, len(cells[0]) * 0.6)]
            if eligible:
                start, end = eligible[0], eligible[-1] + 1
    if start < 0 and result.get("kind") != L("解析表格") and lines == raw:
        ordered = columns(groups)
        if ordered:
            groups = ordered
            lines = ["  ".join(b[4] for b in row) for row in groups]
    if start >= 0 and lines[start:end] != raw[start:end]:
        # Keep line edits when they conflict with the inferred grid.
        start = end = -1
    if (
        start < 0
        and result.get("kind") == L("按位置分列")
        and len(cells) >= 2
        and len(cells[0]) >= 3
        and lines == raw
        and all(len(row) == len(cells[0]) for row in groups)
    ):
        start, end = 0, len(groups)
    parts = []
    for idx, (line, row) in enumerate(zip(lines, groups)):
        if idx == start:
            parts.append(("table", cells))
        if start <= idx < end:
            continue
        kind = "paragraph"
        if len(line) < 96 and len(row) == 1:
            if idx == 0 and h(row) > base * 1.15:
                kind = "title"
            elif h(row) > base * 1.22 or re.match(
                r"^(?:第.{1,5}[章节]|[一二三四五六七八九十]+、|\d+\.\d+\s)", line
            ):
                kind = "heading"
        parts.append((kind, line))
    if result.get("kind") == L("解析表格") and cells:
        parts.append(("table", cells))
    return parts


def markdown(result):
    return "\n\n".join(
        md_table(content)
        if kind == "table"
        else {"heading": "## ", "title": "# ", "paragraph": ""}[kind] + content
        for kind, content in blocks(result)
    )


def word(path, results):
    from docx import Document
    from docx.shared import Pt, RGBColor, Cm
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Cm(1.65)
    sec.top_margin = sec.bottom_margin = Cm(1.8)

    def put(p, s, size, bold=False, col="253350"):
        r = p.add_run(core.safe_cell(s))
        r.font.name = "Calibri"
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = RGBColor.from_string(col)
        r._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.25

    for index, res in enumerate(results):
        if index:
            doc.add_page_break()
        for kind, val in blocks(res):
            if kind == "table":
                if not val:
                    continue
                n = max(map(len, val))
                if not n:
                    continue
                if n > 63 or len(val) * n > 24000:
                    raise ValueError(L("表格列数或单元格过多，建议单独导出 Excel。"))
                table = doc.add_table(rows=0, cols=n)
                table.style = "Table Grid"
                for i, row in enumerate(val):
                    actual = table.add_row()
                    if i == 0:
                        actual._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
                    for c, text in zip(actual.cells, row):
                        shading = OxmlElement("w:shd")
                        shading.set(qn("w:fill"), "5144CE" if not i else "F1F4FF" if i % 2 else "FFFFFF")
                        c._tc.get_or_add_tcPr().append(shading)
                        p = c.paragraphs[0]
                        p.paragraph_format.space_before = Pt(4)
                        put(p, text, 9 if n < 8 else 8, i == 0, "FFFFFF" if not i else "233354")
                doc.add_paragraph().paragraph_format.space_after = Pt(0)
            elif kind in ("title", "heading"):
                put(
                    doc.add_heading(level=1 if kind == "title" else 2),
                    val,
                    19 if kind == "title" else 14,
                    True,
                    "392D91",
                )
            else:
                put(doc.add_paragraph(), val, 11)
    doc.save(path)
