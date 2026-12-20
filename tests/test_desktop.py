"""Portable, offline integration tests. Never access the user's screen or clipboard."""

from pathlib import Path
import os
import sys
import threading
import tempfile
import unittest
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from PIL import Image, ImageDraw, ImageFont
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
import cv2
import desktop
import core
import batch
from main import Window
from ui import init_style
import languages
import ocr_languages
from dialogs import Preferences
from capture import window_rects


class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)
        init_style(cls.app)
        assert cls.app.platformName() == "offscreen"

    def tearDown(self):
        languages.select("zh", self.app)
        ocr_languages.activate("zh")

    def test_os_data_directory(self):
        with tempfile.TemporaryDirectory() as td:
            with (
                patch.dict(os.environ, LOCALAPPDATA=td, XDG_DATA_HOME=td),
                patch("pathlib.Path.home", return_value=Path(td)),
            ):
                expected = Path(td)
                if desktop.MAC:
                    expected = expected / "Library/Application Support"
                self.assertEqual(desktop.app_data(), expected / "ShiziDeskOSS")

    def test_desktop_window(self):
        with patch("desktop.WINDOWS", False), patch("desktop.wayland", return_value=False):
            self.assertEqual(window_rects(), [])
            w = Window(test=True)
            try:
                w.show()
                self.app.processEvents()
                self.assertFalse(w.long_btn.menu().actions()[0].isVisible())
                self.assertTrue(w.long_btn.menu().actions()[1].isVisible())
                self.assertEqual(w.active_hot, "F6")
                self.assertTrue(w.apply_languages("en", "zh"))
                self.app.processEvents()
                dlg = Preferences(w)
                self.assertEqual(dlg.hot.currentData(), "F6")
                dlg.reject()
                with patch.object(w, "capture") as callback:
                    self.assertTrue(w.hotkey.bind("F6"))
                    w.activateWindow()
                    self.app.processEvents()
                    QTest.keyClick(w, Qt.Key_F6)
                    self.app.processEvents()
                    callback.assert_called_once()
                    self.assertTrue(w.hotkey.bind("关闭"))
                    self.assertIsNone(w.hotkey.local)
                with patch("desktop.wayland", return_value=True):
                    w.capture()
                    self.assertFalse(w.capturing)
                    self.assertIn("Wayland", w.status.toolTip())
            finally:
                w.close()

    def test_offline_image_pdf_qr_and_worker(self):
        # Pillow's bundled font avoids differences in installed OS fonts.
        im = Image.new("RGB", (710, 130), "white")
        ImageDraw.Draw(im).text(
            (32, 21), "SHIZI 2026", font=ImageFont.load_default(size=60), fill="black"
        )
        result = core.recognize(im)
        self.assertIn("2026", result["text"], result["text"])
        code = "ShiziDesk-2026"
        qr = Image.fromarray(cv2.QRCodeEncoder_create().encode(code)).resize(
            (180, 180), Image.Resampling.NEAREST
        )
        self.assertEqual(core.read_qr(qr), code)
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "sample 01.pdf"
            im.save(page, "PDF", resolution=150)
            self.assertEqual(core.pages(page), 1)
            self.assertIn("2026", core.recognize(core.load_image(page))["text"])
            if not desktop.WINDOWS:
                # Single synthetic page. Test the actual interpreter path and JSON exchange.
                with patch.object(batch, "memory_ready", return_value=True):
                    value = batch.recognize_page(page, 0, "standard", threading.Event())
                self.assertIn("2026", value["text"])
                self.assertEqual(value["language"], "zh")


if __name__ == "__main__":
    unittest.main()
