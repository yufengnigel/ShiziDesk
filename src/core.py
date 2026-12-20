"""拾字 OCR — CPU inference, reading order and Office exports. No network I/O."""

from languages import L
import ocr_languages as ocr_lang

import os
import re
import time
import json
import statistics
import math
import threading
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont

for name in (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "BLIS_NUM_THREADS",
):
    os.environ[name] = "1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"

PDF_LOCK = threading.Lock()
IMAGE_EXT = (".png", ".jpeg", ".jpg", ".webp", ".bmp", ".tif", ".tiff")
EXT = IMAGE_EXT + (".pdf",)
MAX_PX = 40_000_000
PROFILE = "standard"


def set_profile(key):
    global PROFILE
    if key not in ("standard", "fast", "enhanced"):
        raise ValueError(L("模型配置无效"))
    PROFILE = key


def pages(path):
    if str(path).lower().endswith(".pdf"):
        import pypdfium2 as pdf

        with PDF_LOCK, pdf.PdfDocument(str(path)) as d:
            return len(d)
    return 1


def load_image(path, page=0):
    if str(path).lower().endswith(".pdf"):
        import pypdfium2 as pdf

        with PDF_LOCK, pdf.PdfDocument(str(path)) as doc:
            pg = doc[page]
            w, h = pg.get_size()
            scale = min(2.5, 2160 / max(1, w, h))
            im = pg.render(scale=scale).to_pil().convert("RGB")
            pg.close()
            return im
    with Image.open(path) as im:
        if im.width * im.height > MAX_PX:
            raise ValueError(L("图片过大，请先裁切至 4000 万像素以内"))
        im = ImageOps.exif_transpose(im)
        if "A" in im.getbands() or "transparency" in im.info:
            rgba = im.convert("RGBA")
            bg = Image.new("RGB", im.size, "white")
            bg.paste(rgba, mask=rgba.getchannel("A"))
            return bg
        return im.convert("RGB")


def sample():
    p = Image.new("RGB", (1080, 752), "white")
    d = ImageDraw.Draw(p)

    def label(x, y, s, size=28, bold=False, col="#182745"):
        f = ImageFont.truetype(
            str(Path(os.environ["windir"]) / "Fonts" / ("msyhbd.ttc" if bold else "msyh.ttc")), size
        )
        d.text((x, y), s, font=f, fill=col)

    d.rounded_rectangle((62, 60, 75, 113), 6, fill="#5748de")
    label(96, 52, "设备配件报价单", 42, True)
    label(64, 150, "报价编号：SZ-2026-031", 26)
    label(620, 150, "日期：2026年12月17日", 26)
    grid = [
        ["产品名称", "型号", "数量", "单价（元）", "金额（元）"],
        ["深沟球轴承", "6204-2RS", "6", "128.50", "771.00"],
        ["密封圈", "M20", "10", "8.90", "89.00"],
        ["开口扳手", "8mm", "2", "25.00", "50.00"],
    ]
    xs = [64, 308, 528, 650, 832, 1016]
    for i, row in enumerate(grid):
        y = 238 + i * 80
        for j, s in enumerate(row):
            d.rectangle(
                (xs[j], y, xs[j + 1], y + 80),
                fill="#e7e9f8" if not i else "white",
                outline="#77859e",
                width=2,
            )
            label(xs[j] + 18, y + 20, s, 26, not i)
    label(64, 606, "交货期：7 个工作日", 26)
    label(654, 600, "合计：910.00 元", 32, True, "#4438bb")
    d.line((64, 690, 1016, 690), "#c8d2e6", 2)
    return p


def center(b, axis=0):
    return (b[axis] + b[axis + 2]) / 2


def rows(boxes):
    grouped = []
    for box in sorted(boxes, key=lambda b: center(b, 1)):
        y = center(box, 1)
        if grouped and abs(y - statistics.median(center(b, 1) for b in grouped[-1])) <= max(
            4, 0.47 * min(box[3] - box[1], max(b[3] - b[1] for b in grouped[-1]))
        ):
            grouped[-1].append(box)
        else:
            grouped.append([box])
    for r in grouped:
        r.sort(key=lambda b: b[0])
    return grouped


def detect_grid(rgb, groups):
    """Find continuous ruling lines first. For borderless rows use aligned centers as a hint."""
    import numpy as np
    import cv2

    h, w = rgb.shape[:2]
    bw = cv2.threshold(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), 194, 255, cv2.THRESH_BINARY_INV)[1]

    def lines(axis):
        sz = max(25, int((w if axis == 1 else h) * 0.11))
        kernel = np.ones((1, sz) if axis == 1 else (sz, 1), np.uint8)
        scores = (cv2.morphologyEx(bw, cv2.MORPH_OPEN, kernel) > 0).sum(axis=axis)
        ids = np.flatnonzero(scores > max(30, (w if axis == 1 else h) * 0.17))
        return [int(np.median(a)) for a in np.split(ids, np.flatnonzero(np.diff(ids) > 4) + 1) if len(a)]

    xs, ys = lines(0), lines(1)
    # A horizontal page divider may resemble the bottom table rule after contrast
    # enhancement. Require support from at least two vertical strokes on that row.
    if 3 <= len(xs) <= 65 and 3 <= len(ys) <= 420:
        length = max(15, int(h * 0.06))
        vertical = cv2.morphologyEx(bw, cv2.MORPH_OPEN, np.ones((length, 1), np.uint8))

        def joined(y):
            return (
                sum(bool(vertical[max(0, y - 4) : y + 5, max(0, x - 4) : x + 5].any()) for x in xs) >= 2
            )

        joined_rows = [y for y in ys if joined(y)]
        if len(joined_rows) >= 3:
            ys = joined_rows
    if 3 <= len(xs) <= 65 and 3 <= len(ys) <= 420:
        cells = [[""] * (len(xs) - 1) for _ in range(len(ys) - 1)]
        for row in groups:
            for b in row:
                j = int(np.searchsorted(xs, center(b))) - 1
                i = int(np.searchsorted(ys, center(b, 1))) - 1
                if 0 <= i < len(cells) and 0 <= j < len(cells[0]):
                    cells[i][j] = (cells[i][j] + " " + b[4]).strip()
        if sum(bool(v) for r in cells for v in r) >= 4:
            included = [
                i
                for i, row in enumerate(groups)
                if any(ys[0] < center(b, 1) < ys[-1] and xs[0] < center(b) < xs[-1] for b in row)
            ]
            return cells, "有框表格", [included[0], included[-1] + 1] if included else []
    multi = [r for r in groups if len(r) >= 2]
    if len(multi) >= 2:
        count = statistics.mode([len(r) for r in multi])
        anchors = [r for r in multi if len(r) == count]
        if len(anchors) >= 2 and count <= 64:
            mids = [statistics.median(center(r[i]) for r in anchors) for i in range(count)]
            result = []
            for row in multi:
                cells = [""] * count
                for b in row:
                    k = min(range(count), key=lambda i: abs(mids[i] - center(b)))
                    cells[k] = (cells[k] + " " + b[4]).strip()
                result.append(cells)
            return result, "按位置分列", []
    return [[b[4] for b in r] for r in groups], "按行排列", []


_engine = None
_engine_path = None


def engine(language=None):
    global _engine, _engine_path
    path = ocr_lang.model_path(language or ocr_lang.ACTIVE)
    if _engine is None or path != _engine_path:
        import cv2

        cv2.setNumThreads(1)
        from rapidocr_onnxruntime import RapidOCR

        options = {"rec_model_path": path} if path else {}
        _engine = RapidOCR(
            **options,
            intra_op_num_threads=1,
            inter_op_num_threads=1,
            det_limit_type="max",
            det_limit_side_len=1920,
            det_use_cuda=False,
            rec_use_cuda=False,
            cls_use_cuda=False,
        )
        _engine_path = path
    return _engine


def recognize(im, profile=None, language=None):
    from intelligence import guard

    with guard:
        return _infer(im, profile or PROFILE, language or ocr_lang.ACTIVE)


def _infer(im, profile, language):
    start = time.monotonic()
    import numpy as np

    if im.width * im.height > MAX_PX:
        raise ValueError(L("图片尺寸超出限制，请裁切后重试"))
    source = im.convert("RGB")
    # Keep narrow screenshots legible, split tall documents at whitespace.
    factor = min(1.0, (960 if profile == "fast" else 1920) / source.width)
    if profile == "enhanced":
        factor = min(
            2,
            1920 / source.width,
            25000 / source.height,
            math.sqrt(MAX_PX / (source.width * source.height)),
        )
    elif profile == "standard" and max(source.size) < 620:
        factor = min(2.0, 850 / max(source.size))
    if factor != 1:
        source = source.resize(
            (max(1, round(source.width * factor)), max(1, round(source.height * factor))),
            Image.Resampling.LANCZOS,
        )
    if source.height > 31000:
        raise ValueError(L("长图请分段识别"))
    if profile == "enhanced":
        from PIL import ImageFilter

        source = ImageOps.autocontrast(source, cutoff=0.4).filter(ImageFilter.UnsharpMask(1.1, 110, 3))
    rgb = np.asarray(source)
    blocks = []
    y = 0
    ocr = engine(language)
    while y < source.height:
        end = min(source.height, y + 1920)
        if end < source.height:
            brightness = (rgb[end - 260 : end].min(axis=2) > 212).mean(axis=1)
            end = end - 260 + int(np.argmax(brightness))
        strip = rgb[y:end]
        expanded = np.pad(strip, ((16, 16), (16, 16), (0, 0)), constant_values=255)
        # The bundled Chinese 0/180 classifier can flip upright Hangul.
        result, _ = ocr(
            expanded[:, :, ::-1].copy(),
            use_cls=profile == "enhanced" and language != "ko",
            unclip_ratio=1.45,
        )
        for points, text, score, *_ in result or []:
            if not text.strip():
                continue
            p = np.asarray(points)
            x1, yy1 = p.min(axis=0)
            x2, yy2 = p.max(axis=0)
            blocks.append(
                [
                    max(0, int(x1) - 16),
                    max(0, int(yy1) - 16 + y),
                    min(source.width, int(x2) - 16),
                    min(source.height, int(yy2) - 16 + y),
                    text.strip(),
                    float(round(score, 4)),
                ]
            )
        y = end
    import qr

    codes = qr.read(im, thorough=not blocks and max(im.size) <= 1400)
    if codes:
        blocks = [b for b in blocks if not qr.inside_code(b, codes, factor)]
    qr_values = qr.payloads(codes)
    if qr_values and not blocks:
        return dict(
            text="\n".join(qr_values),
            boxes=[],
            table=[],
            kind="二维码",
            table_span=[],
            elapsed=round(time.monotonic() - start, 2),
            profile=profile,
            language=language,
            uncertain=[],
            qr_codes=qr_values,
            qr_only=True,
        )
    groups = rows(blocks)
    table, kind, span = detect_grid(rgb, groups)
    for i, r in enumerate(groups):
        for b in r:
            b[:4] = [round(x / factor) for x in b[:4]]
            b.append(i)
    text = "\n".join("  ".join(b[4] for b in r) for r in groups)
    flat = [b for r in groups for b in r]
    return dict(
        text=text,
        boxes=flat,
        table=table,
        kind=kind,
        table_span=span,
        qr_codes=qr_values,
        qr_only=False,
        elapsed=round(time.monotonic() - start, 2),
        profile=profile,
        language=language,
        uncertain=[i for i, b in enumerate(flat) if b[5] < 0.88],
    )


def read_qr(image):
    import qr

    return "\n".join(qr.payloads(qr.read(image, thorough=True)))


def fields(text, names):
    out = []
    for name in names:
        rx = r"(?<![\w])" + re.escape(name) + r"(?:[ \t]*[:：][ \t]*|[ \t]{1,})([^\n\t]+)"
        m = re.search(rx, text, re.I)
        if not m:
            out.append("")
            continue
        v = re.split(r" {2,}|[；;]|(?:\s+(?:" + "|".join(map(re.escape, names)) + r")\s*[:：])", m[1])[0]
        out.append(v.strip())
    return out


def safe_cell(s):
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(s))


def write_book(path, sheets):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    wb.remove(wb.active)
    for idx, (name, grid) in enumerate(sheets, 1):
        sheet = wb.create_sheet(str(idx) + " " + re.sub(r"[\[\]:\\/*?]", "_", name)[:24])
        sheet.freeze_panes = "A2"
        sizes = {}
        for i, row in enumerate(grid, 1):
            for j, raw in enumerate(row, 1):
                s = safe_cell(raw)
                cell = sheet.cell(i, j)
                # Preserve identifiers and prevent OCR output from becoming executable formulas.
                if i > 1 and re.fullmatch(r"-?(?:0|[1-9]\d{0,9})(?:\.\d{1,4})?", s):
                    cell.value = float(s) if "." in s else int(s)
                    if "." in s:
                        cell.number_format = "0." + "0" * len(s.split(".")[1])
                else:
                    cell.value = s
                    cell.data_type = "s"
                cell.font = Font(
                    name="Microsoft YaHei",
                    size=10,
                    b=True if i == 1 else False,
                    color="FFFFFF" if i == 1 else "202940",
                )
                cell.fill = PatternFill(
                    "solid", fgColor="504EDB" if i == 1 else ("F1F3FD" if i % 2 == 0 else "FFFFFF")
                )
                cell.alignment = Alignment(vertical="center", wrap_text=True)
                sizes[j] = max(sizes.get(j, 14), min(56, len(s.encode("gb18030", errors="replace")) + 5))
            sheet.row_dimensions[i].height = 28 if i == 1 else 24
        for j, width in sizes.items():
            sheet.column_dimensions[get_column_letter(j)].width = width
        if grid:
            sheet.auto_filter.ref = sheet.dimensions
    wb.save(path)


def export_text(path, entries):
    ext = Path(path).suffix.lower()
    if ext == ".docx":
        from docx import Document

        doc = Document()
        for i, (name, text) in enumerate(entries):
            if i:
                doc.add_page_break()
            if len(entries) > 1:
                doc.add_heading(safe_cell(name), level=2)
            doc.add_paragraph(safe_cell(text))
        doc.save(path)
    elif ext in (".md", ".txt"):
        Path(path).write_text(
            "\n\n".join(
                (("## " if ext == ".md" else "") + name + "\n" if len(entries) > 1 else "") + t
                for name, t in entries
            ),
            encoding="utf-8",
        )
    else:
        raise ValueError(L("请使用 TXT、Markdown 或 Word 文件格式"))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("image")
    parser.add_argument("output")
    parser.add_argument("--page", type=int, default=1)
    parser.add_argument("--profile", choices=["standard", "fast", "enhanced"], default="standard")
    parser.add_argument(
        "--lang", choices=list(ocr_lang.LANGUAGES), default="zh", help="OCR language (e.g. ja, ko, es)"
    )
    args = parser.parse_args()
    if not ocr_lang.ready(args.lang):
        parser.error(f"OCR model missing. Run python tools/fetch_ocr.py {args.lang}")
    if args.page < 1:
        parser.error(L("页码从 1 开始"))
    page = args.page - 1
    result = recognize(load_image(args.image, page), args.profile, args.lang)
    output = Path(args.output)
    if output.resolve() == Path(args.image).resolve():
        raise ValueError(L("不能覆盖原图"))
    with output.open("x", encoding="utf-8") as f:
        if output.suffix.lower() == ".txt":
            f.write(result["text"])
        else:
            json.dump(result, f, ensure_ascii=False)
