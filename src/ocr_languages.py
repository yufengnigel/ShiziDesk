"""Pinned recognizers. The default Chinese/English model comes with RapidOCR."""

from pathlib import Path
from functools import lru_cache
import hashlib
import json
import os
import tempfile
import urllib.request

from languages import L, LOCALES

HOME = Path(__file__).resolve().parent
ROOT = HOME.parent / "models" / "ocr"
PACKS = json.loads((HOME / "ocr-models.json").read_text(encoding="utf-8"))
LANGUAGES = {
    **LOCALES,
    "pt": "Português",
    "it": "Italiano",
    "nl": "Nederlands",
    "pl": "Polski",
    "tr": "Türkçe",
    "hu": "Magyar",
    "id": "Bahasa Indonesia",
    "sv": "Svenska",
    "cs": "Čeština",
    "da": "Dansk",
    "no": "Norsk",
    "fi": "Suomi",
    "ro": "Română",
    "ru": "Русский",
    "uk": "Українська",
    "be": "Беларуская",
}
PACK_FOR = {
    "zh": None,
    "zh-Hant": "chinese_cht",
    "en": "en",
    "ja": "japan",
    "ko": "korean",
    "ru": "cyrillic",
    "uk": "cyrillic",
    "be": "cyrillic",
}
ACTIVE = "zh"


def label(code):
    return L("中文 + 英文") if code == "zh" else LANGUAGES[code]


def pack(code):
    if code not in LANGUAGES:
        raise ValueError(L("不支持的识别语言"))
    key = PACK_FOR.get(code, "latin")
    return PACKS[key] if key else None


@lru_cache(maxsize=16)
def _valid(path, size, mtime, digest):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest() == digest


def ready(code):
    record = pack(code)
    if record is None:
        return True
    path = ROOT / record["file"]
    try:
        info = path.stat()
        return _valid(path, info.st_size, info.st_mtime_ns, record["sha256"])
    except OSError:
        return False


def model_path(code):
    record = pack(code)
    if not ready(code):
        raise ValueError(L("请先安装并校验识别模型 · {0}", label(code)))
    return str(ROOT / record["file"]) if record else None


def activate(code):
    global ACTIVE
    model_path(code)
    ACTIVE = code


def download(code, stop=None):
    spec = pack(code)
    if ready(code):
        return label(code)
    ROOT.mkdir(exist_ok=True, parents=True)
    url = spec["url"]
    if not url.startswith("https://www.modelscope.cn/models/RapidAI/RapidOCR/"):
        raise ValueError(L("模型下载失败，请检查网络或手动安装。"))
    try:
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            path = Path(tmp) / "download.tmp"
            sha = hashlib.sha256()
            with urllib.request.urlopen(url, timeout=25) as source, path.open("xb") as output:
                if not source.geturl().startswith("https://"):
                    raise ValueError(L("模型下载失败，请检查网络或手动安装。"))
                while block := source.read(128 * 1024):
                    if stop and stop.is_set():
                        raise InterruptedError()
                    if output.tell() + len(block) > 32_000_000:
                        raise ValueError(L("模型校验失败"))
                    sha.update(block)
                    output.write(block)
            if sha.hexdigest() != spec["sha256"]:
                raise ValueError(L("模型校验失败"))
            if stop and stop.is_set():
                raise InterruptedError()
            os.replace(path, ROOT / spec["file"])
    except InterruptedError:
        raise ValueError(L("任务已取消")) from None
    except OSError:
        raise ValueError(L("模型下载失败，请检查网络或手动安装。")) from None
    return label(code)
