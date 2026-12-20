"""Language choices for GlyphSkiff. Keep display text separate from stored identifiers."""

from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
LOCALES = {
    "zh": "简体中文",
    "zh-Hant": "繁體中文",
    "en": "English",
    "ja": "日本語",
    "ko": "한국어",
    "es": "Español",
    "fr": "Français",
    "de": "Deutsch",
}
_active = "zh"
_messages = {}
_qt = None


def resolve(value):
    parts = str(value or "").replace("_", "-").lower().split("-")
    if parts[0] == "zh" and any(k in parts for k in ("tw", "hk", "mo", "hant")):
        return "zh-Hant"
    return parts[0] if parts[0] in LOCALES else "en"


def language():
    return _active


def L(source, *args):
    text = _messages.get(source, source)
    if sys.platform == "darwin":
        text = text.replace("Ctrl+", "⌘").replace("Strg+", "⌘")
    return text.format(*args) if args else text


def select(code, app=None):
    global _active, _messages, _qt
    key = resolve(code)
    table = (
        {}
        if key == "zh"
        else json.loads((HERE / "locales" / (key + ".json")).read_text(encoding="utf-8"))
    )
    _active, _messages = key, table
    if app is None:
        return
    from PySide6.QtCore import QLibraryInfo, QLocale, QTranslator

    if _qt:
        app.removeTranslator(_qt)
    qt_code = {"zh": "zh_CN", "zh-Hant": "zh_TW"}.get(key, key)
    QLocale.setDefault(QLocale(qt_code))
    _qt = QTranslator()
    directory = QLibraryInfo.path(QLibraryInfo.TranslationsPath)
    packaged = HERE.parent / "bin/Lib/site-packages/PySide6/translations"
    if packaged.is_dir():
        directory = str(packaged)
    if _qt.load("qtbase_" + qt_code, directory):
        app.installTranslator(_qt)
    app.setApplicationName(L("映字舟 OCR"))


def initial(prefs, system):
    saved = prefs.value("language", "")
    return resolve(saved or system)


def operation_label(key):
    for prefix in ("提取 · ", "插件 · ", "模板 · "):
        if key.startswith(prefix):
            tail = key[len(prefix) :]
            return L(prefix) + (
                L(tail) if prefix == "提取 · " or (prefix == "插件 · " and tail == "添加行号") else tail
            )
    return L(key)


def default_label(name):
    return L(name) if name in ("清理并编号", "产品表格转网页", "汇总联系人", "添加行号") else name
