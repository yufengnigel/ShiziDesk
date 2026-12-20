"""Small QR codes, mixed layouts and shortcut conflicts on an isolated Qt screen."""

import os
import sys
import time
import json
import traceback
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from unittest.mock import patch
from PIL import Image, ImageDraw, ImageFont, ImageOps
from main import Window
from PySide6.QtWidgets import QApplication, QPlainTextEdit, QDialog
from ui import init_style, qimage
from dialogs import Preferences
import core
import cv2
import numpy as np
import qr

app = QApplication([])
assert app.platformName() == "offscreen"
app.setQuitOnLastWindowClosed(False)
init_style(app)
cv2.setNumThreads(1)
out = Path(__file__).resolve().parents[1] / "evidence"
out.mkdir(exist_ok=True)
report = {"ok": False, "checks": []}
events = []
sys.excepthook = lambda t, v, tb: events.append(t.__name__)


def expect(value, label):
    if not value:
        raise AssertionError(label)
    report["checks"].append(label)


def wait(w):
    t = time.monotonic()
    while w.job is not None:
        app.processEvents()
        time.sleep(0.01)
        if time.monotonic() - t > 35:
            raise AssertionError("timeout")
    app.processEvents()


def make(text):
    pixels = cv2.QRCodeEncoder_create().encode(text)
    ys, xs = np.where(pixels < 128)
    raw = Image.fromarray(pixels[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1])
    base = Image.new("RGB", (155, 137), "#f2f4f8")
    base.paste(raw.resize((118, 118), Image.Resampling.BILINEAR), (13, 7))
    return base


def auto(w, im, body):
    w.library.data["auto"] = "清理并编号"
    w.clip = True
    clip = QApplication.clipboard()
    before = clip.text()
    w.captured("ocr", qimage(im))
    wait(w)
    it = w.desk.item
    expect(
        it.result.get("qr_only") and it.result["text"] == body and it.result["boxes"] == [],
        "Auto screenshot QR-only result",
    )
    expect(
        w.desk.editor.toPlainText() == body
        and w.desk.tabs[0].text() == "二维码"
        and it.status == "已读出二维码",
        "Right pane and session agree",
    )
    expect(
        w.desk.copybtn.isEnabled() and w.desk.exp.isEnabled() and w.desk.stack.currentIndex() == 0,
        "Copy and export enabled",
    )
    expect(not it.result.get("ai") and clip.text() == before, "QR bypasses auto-workflow and auto-copy")
    expect(
        w.desk.qrbtn.text() == "二维码" and "二维码" in w.status.toolTip(),
        "Button and footer indicate a readable QR code",
    )
    seen = []

    def fake_exec(win):
        seen.append(win.findChild(QPlainTextEdit).toPlainText() == body)
        return QDialog.Rejected

    with patch.object(QDialog, "exec", fake_exec):
        w.desk.qrbtn.click()
    expect(seen == [True], "User-triggered QR dialog contains original decoded bytes as text")
    it.result["qr_codes"] = []
    with patch.object(QDialog, "exec", fake_exec):
        w.desk.qrbtn.click()
    expect(seen == [True, True], "Manual button works with an uncached source")
    it.result["qr_codes"] = [body]
    w.clip = False
    w.library.data["auto"] = ""
    return it


def shortcut(w):
    prefs = w.hot
    w.hot = "Ctrl+Alt+X"
    key = w.hotkey

    def attempt(name):
        key.last_error = 1409 if name == "Ctrl+Alt+X" else 0
        return not key.last_error

    with patch.object(w, "test", False), patch.object(key, "bind", side_effect=attempt):
        w.update_hot()
        expect(
            w.hot == "Ctrl+Alt+X"
            and w.active_hot == "Ctrl+Alt+Shift+X"
            and w.active_hot in w.hottext.text(),
            "Fallback active, original preference retained",
        )
        dialog = Preferences(w)
        expect(
            dialog.hot.findText(w.active_hot) >= 0 and dialog.hot.currentText() == w.hot,
            "Both shortcuts in preferences",
        )
        dialog.reject()
        w.hot = "关闭"
        w.update_hot()
        expect(w.active_hot == "关闭" and "未启用" in w.hottext.text(), "Explicit disable honored")
    w.hot = prefs
    w.update_hot()


def check():
    w = Window(test=True)
    w.show()
    app.processEvents()
    shortcut(w)
    s = "https://example.invalid/products/AB-00214?view=check&v=2"
    sim = make(s)
    for label, pic in [
        ("155x137", sim),
        ("tight", sim.crop((13, 7, 131, 125))),
        ("inverted", ImageOps.invert(sim)),
        ("90 degree", sim.transpose(Image.Transpose.ROTATE_90)),
        ("blurred preview", sim.resize((424, 374), Image.Resampling.BILINEAR)),
    ]:
        expect(core.read_qr(pic) == s, "Synthetic " + label)
    blank = Image.new("RGB", (155, 137), "white")
    expect(
        core.read_qr(blank) == "" and not core.recognize(blank).get("qr_codes"),
        "Empty screenshot has no false positive",
    )
    pair = Image.new("RGB", (370, 152), "white")
    pair.paste(sim, (2, 4))
    pair.paste(make("case-02"), (205, 4))
    expect(set(qr.payloads(qr.read(pair))) == {s, "case-02"}, "Multi-QR discovery")
    it = auto(w, sim, s)
    w.grab().save(str(out / "qr-synthetic.png"))
    w.desk.copybtn.click()
    expect(QApplication.clipboard().text() == s, "Copy button on isolated offscreen clipboard")
    mixed = Image.new("RGB", (680, 191), "white")
    f = ImageFont.truetype(str(Path(os.environ["windir"]) / "Fonts" / "msyh.ttc"), 36)
    ImageDraw.Draw(mixed).text((30, 60), "产品编号 AB-123", font=f, fill="black")
    mixed.paste(sim, (480, 26))
    w.new_image("混排测试", qimage(mixed))
    wait(w)
    r = w.desk.item.result
    expect(
        "AB-123" in r["text"] and s not in r["text"] and r["qr_codes"] == [s] and not r["qr_only"],
        "OCR labels and QR contents separated",
    )
    expect(
        w.desk.tabs[0].text() == "文字" and w.desk.qrbtn.text() == "二维码", "Mixed UI preserves text"
    )
    w.list.setCurrentRow(w.items.index(it))
    expect(
        w.desk.tabs[0].text() == "二维码" and w.desk.editor.toPlainText() == s,
        "Session switching preserves QR content",
    )
    w.close()
    app.processEvents()
    expect(not events, "No uncaught Qt callback errors")
    report["ok"] = True


try:
    check()
except Exception as exc:
    report["error_type"] = type(exc).__name__
    report["line"] = traceback.extract_tb(exc.__traceback__)[-1].lineno
    report["caller"] = traceback.extract_tb(exc.__traceback__)[-2].lineno
report["passed"] = len(report["checks"])
name = "qr-check.json"
(out / name).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
print(report)
sys.exit(0 if report["ok"] else 1)
