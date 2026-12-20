"""UI switching, localization coverage, model integrity and request routing."""

import ast
import io
import json
import os
from pathlib import Path
from string import Formatter
import sys
import tempfile
import unittest
from unittest.mock import patch
import base64
import http.client
from contextlib import closing, nullcontext

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from PySide6.QtCore import QSettings
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication
from PIL import Image
from automation import LocalAPI
from dialogs import Preferences
from jobs import Item, Queue
import languages
from languages import L
from main import Window
import ocr_languages as ocr
from tools_ui import Workflow, FieldDialog
from ui import init_style


ROOT = Path(__file__).resolve().parents[1]


def variables(text):
    return sorted((key, spec) for _, key, spec, _ in Formatter().parse(text) if key is not None)


class TestLanguages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)
        init_style(cls.app)

    def tearDown(self):
        languages.select("zh", self.app)
        ocr.activate("zh")

    def test_catalogs(self):
        direct = set()
        for path in (ROOT / "src").glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf8"))):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == "L"
                ):
                    key = node.args[0]
                    if isinstance(key, ast.Constant):
                        direct.add(key.value)
                        self.assertEqual(len(variables(key.value)), len(node.args) - 1)
        baseline = None
        for code in languages.LOCALES:
            if code == "zh":
                continue
            table = json.loads((ROOT / "src" / "locales" / (code + ".json")).read_text(encoding="utf8"))
            self.assertFalse(direct - table.keys())
            if baseline is None:
                baseline = table.keys()
            self.assertEqual(table.keys(), baseline)
            for key, value in table.items():
                self.assertEqual(variables(key), variables(value))
                if key != " 页":
                    self.assertTrue(value.strip(), key)

    def test_system_and_persisted_locale(self):
        with tempfile.TemporaryDirectory() as temp:
            path = str(Path(temp) / "settings.ini")
            prefs = QSettings(path, QSettings.IniFormat)
            for name, expect in [
                ("zh_HK", "zh-Hant"),
                ("zh-TW", "zh-Hant"),
                ("zh_CN", "zh"),
                ("de-AT", "de"),
                ("es_MX", "es"),
                ("ko_KR", "ko"),
                ("ja-JP", "ja"),
                ("fr_CA", "fr"),
                ("xx", "en"),
            ]:
                self.assertEqual(languages.initial(prefs, name), expect)
            prefs.setValue("language", "ja")
            prefs.sync()
            self.assertEqual(languages.initial(QSettings(path, QSettings.IniFormat), "en_US"), "ja")

    def test_live_switch_preserves_edits_and_workflow_keys(self):
        w = Window(test=True)
        try:
            w.show()
            im = QImage(100, 80, QImage.Format_RGB32)
            im.fill(0xFFFFFFFF)
            item = Item(
                "合计",
                image=im,
                status="已完成",
                result={"text": "保留原文", "boxes": [], "table": [["ABC"]], "ai": "ok", "elapsed": 0.1},
            )
            w.append_items([item])
            w.desk.editor.setPlainText("原文 + English")
            w.desk.table.item(0, 0).setText("A-2026")
            w.desk.ai.setPlainText("編集済み")
            w.desk.tabs[1].click()
            w.fields = "SKU,ID"
            for code in [*languages.LOCALES, "zh"]:
                self.assertTrue(w.apply_languages(code, "zh"))
                self.app.processEvents()
                self.assertEqual(w.desk.editor.toPlainText(), "原文 + English")
                self.assertEqual(w.desk.table.item(0, 0).text(), "A-2026")
                self.assertEqual(w.desk.ai.toPlainText(), "編集済み")
                self.assertEqual(w.desk.stack.currentIndex(), 1)
                self.assertEqual(w.fields, "SKU,ID")
                self.assertEqual(item.label, "合计")
                self.assertEqual(w.title.text(), L("识别工作台"))
                d = Preferences(w)
                self.assertEqual(d.languages.ui.currentData(), code)
                self.assertEqual(d.languages.ocr.currentData(), "zh")
                d.reject()
                flow = Workflow(w)
                self.assertEqual(flow.operations(), w.library.data["flows"]["清理并编号"])
                flow.source.setCurrentIndex(0)
                flow.plus()
                self.assertEqual(flow.operations()[-1], "清理多余空白")
                flow.reject()
                form = FieldDialog(w, [item])
                form.scene.setCurrentIndex(1)
                self.assertEqual(form.keys.text(), L("报价编号，日期，交货期，合计"))
                form.reject()
                w.fields = "SKU,ID"
        finally:
            w.close()

    def test_ocr_packs_and_integrity(self):
        self.assertEqual(len(ocr.LANGUAGES), 24)
        self.assertEqual(ocr.pack("es"), ocr.pack("fr"))
        with tempfile.TemporaryDirectory() as temp, patch.object(ocr, "ROOT", Path(temp)):
            self.assertTrue(ocr.ready("zh"))
            self.assertFalse(ocr.ready("ko"))
            with self.assertRaises(ValueError):
                ocr.activate("ko")
            self.assertEqual(ocr.ACTIVE, "zh")
            target = Path(temp) / ocr.pack("ko")["file"]
            target.write_bytes(b"original")
            with patch("urllib.request.urlopen") as mock:
                mock.return_value.__enter__.return_value.geturl.return_value = (
                    "https://example.invalid/model"
                )
                mock.return_value.__enter__.return_value.read.side_effect = [b"damaged", b""]
                with self.assertRaises(ValueError):
                    ocr.download("ko")
            self.assertEqual(target.read_bytes(), b"original")

    def test_queue_keeps_selected_language(self):
        with patch.object(ocr, "ACTIVE", "es"):
            job = Queue([])
        self.assertEqual(job.language, "es")
        with (
            patch("jobs.batch.reserve", return_value=nullcontext()),
            patch("jobs.batch.recognize_page", return_value={"text": "hola"}) as worker,
        ):
            job.batch([Item("p", "sample.pdf", 1)])
            self.assertEqual(worker.call_args.args[-1], "es")

    def test_api_language_is_per_request(self):
        api = LocalAPI()
        with io.BytesIO() as output:
            Image.new("RGB", (40, 40), "white").save(output, "PNG")
            data = base64.b64encode(output.getvalue()).decode()
        try:
            for code, status in [("ko", 200), ("unknown", 400)]:
                with (
                    closing(http.client.HTTPConnection("127.0.0.1", api.port, timeout=5)) as client,
                    patch("ocr_languages.ready", side_effect=lambda value: value == "ko"),
                    patch("core.recognize", return_value={"text": "한국어"}) as recognize,
                ):
                    client.request(
                        "POST",
                        "/v1/ocr",
                        json.dumps({"language": code, "image": data}).encode(),
                        {"Authorization": "Bearer " + api.secret},
                    )
                    response = client.getresponse()
                    self.assertEqual(response.status, status)
                    response.read()
                    if status == 200:
                        self.assertEqual(recognize.call_args.kwargs["language"], code)
                    else:
                        recognize.assert_not_called()
                    self.assertEqual(ocr.ACTIVE, "zh")
        finally:
            api.close().join(timeout=3)


if __name__ == "__main__":
    unittest.main()
