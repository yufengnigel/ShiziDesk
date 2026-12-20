"""Off-screen checks: never grab a desktop or touch the system clipboard."""

import sys
import json
import time
import traceback
import tempfile
from pathlib import Path
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt, QPoint, QPointF, QRect
from main import Window
from dialogs import Extract, Preferences
from capture import Capture
from dialogs import PdfPages
import core


def check(app):
    base = Path(__file__).resolve().parents[1]
    ev = base / "evidence"
    ev.mkdir(exist_ok=True)
    result = {"ok": False, "checks": [], "python": sys.executable}

    def expect(test, name):
        if not test:
            raise AssertionError(name)
        result["checks"].append(name)

    def wait_while(condition, seconds=60):
        t = time.monotonic()
        while condition():
            app.processEvents()
            if time.monotonic() - t > seconds:
                raise TimeoutError("task timed out")
            time.sleep(0.02)
        app.processEvents()

    prev = sys.excepthook
    errs = []
    sys.excepthook = lambda *err: errs.append("".join(traceback.format_exception(*err)))
    try:
        assert app.platformName() == "offscreen"
        w = Window(test=True)
        w.show()
        app.processEvents()
        expect(
            w.pages.currentIndex() == 0 and not w.hotkey.registered and w.tray is None,
            "start isolated without OS shortcuts, tray or screen capture",
        )
        w.grab().save(str(ev / "start.png"))
        before = time.monotonic()
        w.demo()
        wait_while(lambda: w.job is not None)
        d = w.desk
        item = w.items[0]
        r = item.result
        result["demo_seconds"] = round(time.monotonic() - before, 3)
        result["ocr"] = r.get("text", item.error)
        expect(
            "SZ-2026-031" in result["ocr"] and "910.00" in result["ocr"],
            "offline OCR on generated quote, no cached result",
        )
        expect(
            len(r["table"]) == 4
            and all(len(row) == 5 for row in r["table"])
            and r["table"][1][1] == "6204-2RS",
            "detect 4x5 ruled table and model number",
        )
        expect(
            core.fields(r["text"], ["报价编号", "日期", "合计"])
            == ["SZ-2026-031", "2026年12月17日", "910.00元"],
            "label extraction into a row",
        )
        w.grab().save(str(ev / "result.png"))
        v = d.view

        def pos(i):
            return (v.offset() + v.chars[i][1].center() * v.factor()).toPoint()

        QTest.mousePress(v, Qt.LeftButton, Qt.NoModifier, pos(6))
        QTest.mouseMove(v, pos(0))
        QTest.mouseRelease(v, Qt.LeftButton, Qt.NoModifier, pos(0))
        expect(v.selected() == "设备配件报价单", "reverse-drag image text selection")
        old = v.factor()
        v.move_zoom(1.25)
        expect(v.factor() > old and v.hit(v.at(pos(1))) == 1, "selection survives zoom")
        v.fit()
        d.tabs[1].click()
        app.processEvents()
        w.grab().save(str(ev / "table.png"))
        expect(
            d.table.rowCount() == 4 and d.table.columnCount() == 5, "table widget, columns, row count"
        )
        d.table.item(1, 1).setText("新的型号")
        expect(item.result["table"][1][1] == "新的型号", "cell editing reaches export model")
        d.table.item(1, 1).setText("6204-2RS")
        d.tabs[2].click()
        expect(
            not w.api and not w.token and d.stack.currentIndex() == 2,
            "AI tab opens without sending data",
        )
        d.tabs[0].click()
        s = Preferences(w)
        s.show()
        app.processEvents()
        s.grab().save(str(ev / "settings.png"))
        s.reject()
        ex = Extract(w, w.good())
        ex.show()
        app.processEvents()
        ex.grab().save(str(ev / "fields.png"))
        expect(ex.grid.item(0, 1).text() == "SZ-2026-031", "extract dialog finds quote ID")
        ex.reject()
        pin = w.open_pin(item.original(), r["boxes"])
        app.processEvents()
        pin.view.anchor = 0
        pin.view.end = 6
        expect(pin.view.selected() == "设备配件报价单", "pinned image exposes selectable text")
        pin.fade.setValue(80)
        pin.grab().save(str(ev / "pin.png"))
        pin.close()
        im = item.original()
        c = Capture(im, QRect(0, 0, 1080, 752), 1, [])
        c.show()
        app.processEvents()
        from PySide6.QtGui import QMouseEvent
        from PySide6.QtCore import QEvent

        point = QPointF(156, 106)
        app.sendEvent(
            c, QMouseEvent(QEvent.MouseMove, point, point, Qt.NoButton, Qt.NoButton, Qt.NoModifier)
        )
        app.processEvents()
        expect(
            c.pixel_at() == QPoint(156, 106) and not c.grab().isNull(),
            "magnifier maps cursor to source pixel",
        )
        QTest.mousePress(c, Qt.LeftButton, Qt.NoModifier, QPoint(1030, 580))
        QTest.mouseMove(c, QPoint(40, 135))
        QTest.mouseRelease(c, Qt.LeftButton, Qt.NoModifier, QPoint(40, 135))
        expect(
            c.ready and c.cropped().width() == 991 and c.cropped().height() == 446,
            "reverse screen crop and toolbar",
        )
        for mode, a, b in [
            ("矩形", (798, 314), (1006, 386)),
            ("箭头", (695, 213), (805, 301)),
            ("马赛克", (176, 150), (347, 194)),
        ]:
            c.tool_buttons[mode].click()
            QTest.mousePress(c, Qt.LeftButton, Qt.NoModifier, QPoint(*a))
            QTest.mouseMove(c, QPoint(*b))
            QTest.mouseRelease(c, Qt.LeftButton, Qt.NoModifier, QPoint(*b))
        app.processEvents()
        c.grab().save(str(ev / "overlay.png"))
        expect(
            len(c.edits) == 3 and c.cropped() != im.copy(c.sel_px()),
            "rectangle, arrow, mosaic rendering",
        )
        c.undo()
        expect(len(c.edits) == 2, "undo annotation")
        got = []
        c.done.connect(lambda status, image: got.append(status))
        QTest.keyClick(c, Qt.Key_Return)
        QTest.keyClick(c, Qt.Key_Escape)
        expect(got == ["ocr", "cancel"], "enter to recognize and escape to cancel")
        c.close()
        two = Capture(im, QRect(0, 0, 540, 376), 2, [])
        two.rect_sel = QRect(20, 20, 110, 52)
        two.ready = True
        expect(two.cropped().size().toTuple() == (220, 104), "2x scale mapping")
        two.close()
        import cv2
        import numpy as np
        from PIL import Image

        qr = cv2.QRCodeEncoder_create().encode("SHIZI-2048")
        qr = Image.fromarray(np.pad(qr, 3, constant_values=255)).resize(
            (240, 240), Image.Resampling.NEAREST
        )
        expect(core.read_qr(qr) == "SHIZI-2048", "offline QR decode on generated pixels")
        raw = cv2.QRCodeEncoder_create().encode("https://example.invalid/scan/1234567890?ref=screen")
        ys, xs = np.where(raw < 128)
        symbol = Image.fromarray(raw[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1])
        small = Image.new("RGB", (155, 137), "#f2f4f8")
        small.paste(symbol.resize((118, 118), Image.Resampling.BILINEAR), (13, 7))
        decoded = core.recognize(small)
        expect(
            decoded.get("qr_only")
            and decoded["text"] == "https://example.invalid/scan/1234567890?ref=screen",
            "QR-only screenshot automatically decoded on a small 155x137 frame",
        )
        expect(
            core.read_qr(small.crop((13, 7, 131, 125))) == decoded["text"],
            "Manual decode agrees on a tightly cropped QR",
        )
        from jobs import TextAssist
        from unittest.mock import patch

        reply = []
        client = TextAssist(item, "https://example.invalid/v1", "", "local-test", "rewrite", "a test")
        client.output.connect(lambda it, body, ok: reply.append((body, ok)))
        with patch("urllib.request.build_opener") as op:
            op.return_value.open.return_value.__enter__.return_value.read.return_value = (
                b'{"choices":[{"message":{"content":"test output"}}]}'
            )
            client.run()
            request = op.return_value.open.call_args.args[0]
            expect(
                reply == [("test output", True)]
                and request.full_url == "https://example.invalid/v1/chat/completions"
                and b"base64" not in request.data,
                "mocked text-only AI request, no external calls",
            )
        core.write_book(ev / "quote.xlsx", [("报价单", r["table"])])
        core.export_text(ev / "quote.docx", [(item.label, r["text"])])
        from openpyxl import load_workbook
        from docx import Document

        wb = load_workbook(ev / "quote.xlsx")
        expect(
            wb.active["E2"].value == 771 and wb.active["B2"].value == "6204-2RS",
            "Excel readback preserves amount and product model",
        )
        wb.close()
        expect(
            "SZ-2026-031" in Document(ev / "quote.docx").paragraphs[0].text, "Word readback preserves ID"
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "check.xlsx"
            core.write_book(
                p, [("test", [["id", "formula", "big"], ["000127", "=1+1", "12345678901234567"]])]
            )
            wb = load_workbook(p)
            expect(
                wb.active["A2"].value == "000127"
                and wb.active["B2"].data_type == "s"
                and wb.active["C2"].value == "12345678901234567",
                "leading zeros, long identifiers and literal formulas",
            )
            wb.close()
        before = item.result["text"]
        d.editor.appendPlainText("备注")
        w.home_page()
        w.list.setCurrentRow(0)
        expect("备注" in d.editor.toPlainText(), "edits survive switching tasks")
        d.editor.setPlainText(before)
        w.resize(935, 635)
        app.processEvents()
        w.grab().save(str(ev / "small.png"))
        expect(w.width() <= 950, "compact window layout")
        w.remove_current()
        expect(not w.items and w.pages.currentIndex() == 0, "remove result without deleting source")
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "two-pages.pdf"
            import pypdfium2 as pdfium

            with pdfium.PdfDocument.new() as doc:
                for _ in range(2):
                    doc.new_page(200, 200).close()
                doc.save(str(pdf))
            expect(core.pages(pdf) == 2, "two-page PDF page count")
            dialog = PdfPages(w, str(pdf), 2)
            dialog.spin.setValue(2)
            dialog.page()
            expect(dialog.single and dialog.spin.value() == 2, "choose one PDF page")
        w.close()
        app.processEvents()
        if errs:
            raise RuntimeError(str(errs))
        result["ok"] = True
    except BaseException:
        result["error"] = traceback.format_exc()
        if errs:
            result["qt_errors"] = errs
    finally:
        sys.excepthook = prev
        (ev / "self-test.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
        )
    return 0 if result["ok"] else 1
