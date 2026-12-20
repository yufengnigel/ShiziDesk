"""Offline font-dependent smoke test. Install the six OCR language packs before running."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import core
import ocr_languages as ocr
from PIL import Image, ImageDraw
from desktop import document_font

samples = {
    "zh": "中文文字识别2026",
    "en": "English text 2026",
    "zh-Hant": "繁體中文文字識別",
    "ja": "日本語の文字認識",
    "ko": "한국어 문자 인식",
    "es": "Español acción número",
    "fr": "École française été",
    "de": "Grüße aus München",
    "it": "Caffè italiano",
    "pt": "São Paulo ação",
    "nl": "Nederlands papier",
    "pl": "Polska książka",
    "tr": "Türkçe metin",
    "hu": "Magyar nyelv",
    "id": "Bahasa Indonesia",
    "sv": "Svenska språk",
    "cs": "Český jazyk",
    "da": "Dansk sprog",
    "no": "Norsk språk",
    "fi": "Suomen kieli",
    "ro": "Limba română",
    "ru": "Привет мир",
    "uk": "Українська мова",
    "be": "Беларуская мова",
}
assert set(samples) == set(ocr.LANGUAGES)
sheet = Image.new("RGB", (700, 120 * len(samples)), "white")
d = ImageDraw.Draw(sheet)
for i, (code, label) in enumerate(samples.items()):
    font = document_font(46, code)
    d.text((28, i * 120 + 18), label, font=font, fill="black")
data = {}
for i, (code, label) in enumerate(samples.items()):
    ocr.activate(code)
    section = sheet.crop((0, i * 120, 700, (i + 1) * 120))
    r = core.recognize(section)
    assert r["language"] == code
    data[code] = [label, r["text"], r["text"] == label]
    if label != r["text"]:
        print(code, data[code], flush=True)
print("Exact", sum(i[2] for i in data.values()), "/", len(data))
if not all(item[2] for item in data.values()):
    raise SystemExit(1)
