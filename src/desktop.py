"""Platform details used by both the Qt app and its headless workers."""

import ctypes
from functools import lru_cache
import os
from pathlib import Path
import platform
import subprocess
import sys

from PIL import ImageFont

WINDOWS = sys.platform == "win32"
MAC = sys.platform == "darwin"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def app_data():
    if WINDOWS:
        base = Path(os.environ["LOCALAPPDATA"])
    elif MAC:
        base = Path.home() / "Library" / "Application Support"
    else:
        xdg = Path(os.environ.get("XDG_DATA_HOME", ""))
        base = xdg if xdg.is_absolute() else Path.home() / ".local" / "share"
    return base / "ShiziDeskOSS"


def system_label():
    name = "macOS" if MAC else platform.system()
    cpu = {"AMD64": "x64", "x86_64": "x64", "aarch64": "arm64"}.get(
        platform.machine(), platform.machine()
    )
    return f"{name} {cpu}"


def wayland():
    if WINDOWS or MAC:
        return False
    from PySide6.QtGui import QGuiApplication

    return QGuiApplication.platformName().startswith("wayland") or (
        os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland"
        and QGuiApplication.platformName() == "xcb"
    )


def screen_access():
    """Ask macOS for screen recording access only on an explicit capture action."""
    if not MAC:
        return True
    cg = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
    for name in ("CGPreflightScreenCaptureAccess", "CGRequestScreenCaptureAccess"):
        check = getattr(cg, name)
        check.argtypes = []
        check.restype = ctypes.c_bool
        if check():
            return True
    return False


def font_families(code):
    if WINDOWS:
        primary = {
            "ja": "Yu Gothic UI",
            "ko": "Malgun Gothic",
            "zh": "Microsoft YaHei UI",
            "zh-Hant": "Microsoft JhengHei UI",
        }.get(code, "Segoe UI")
        choices = [
            primary,
            "Segoe UI",
            "Microsoft YaHei UI",
            "Yu Gothic",
            "Malgun Gothic",
            "Segoe UI Symbol",
        ]
    elif MAC:
        choices = [
            {
                "ja": "Hiragino Sans",
                "ko": "Apple SD Gothic Neo",
                "zh-Hant": "PingFang TC",
                "zh": "PingFang SC",
            }.get(code, "Helvetica Neue"),
            "Helvetica Neue",
            "PingFang SC",
            "Hiragino Sans",
            "Apple SD Gothic Neo",
            "Apple Symbols",
        ]
    else:
        face = {"ja": "JP", "ko": "KR", "zh-Hant": "TC", "zh": "SC"}.get(code)
        choices = [
            "Noto Sans CJK " + face if face else "Noto Sans",
            "DejaVu Sans",
            "Noto Sans CJK SC",
            "Noto Sans CJK JP",
            "Noto Sans CJK KR",
        ]
    return list(dict.fromkeys(choices))


def font_files(code, bold):
    """Yield (file, collection index) in preference order for a document script."""
    cjk = {"ja": 0, "ko": 1, "zh": 2, "zh-Hant": 3}
    if WINDOWS:
        font_dir = Path(os.environ["windir"]) / "Fonts"
        file = {
            "zh": ("msyh.ttc", "msyhbd.ttc"),
            "zh-Hant": ("msjh.ttc", "msjhbd.ttc"),
            "ko": ("malgun.ttf", "malgunbd.ttf"),
            "ja": ("YuGothM.ttc", "YuGothB.ttc"),
        }.get(code, ("segoeui.ttf", "segoeuib.ttf"))
        yield font_dir / file[bool(bold)], 0
        yield font_dir / "msyh.ttc", 0
    if MAC:
        root = Path("/System/Library/Fonts")
        if code == "ja":
            yield root / ("ヒラギノ角ゴシック W6.ttc" if bold else "ヒラギノ角ゴシック W3.ttc"), 0
        if code == "ko":
            yield root / "AppleSDGothicNeo.ttc", 0
        if code in cjk:
            for folder in (root, Path("/Library/Fonts")):
                yield folder / "PingFang.ttc", 0
            yield root / "STHeiti Medium.ttc", 0
            yield root / "STHeiti Light.ttc", 0
        else:
            yield root / "Supplemental" / ("Arial Bold.ttf" if bold else "Arial.ttf"), 0
    if code in cjk:
        name = "NotoSansCJK-Bold.ttc" if bold else "NotoSansCJK-Regular.ttc"
        for folder in (
            Path("/usr/share/fonts/opentype/noto"),
            Path("/usr/share/fonts/noto-cjk"),
            Path("/usr/share/fonts/google-noto-sans-cjk-fonts"),
            Path.home() / ".local/share/fonts",
            Path.home() / "Library/Fonts",
            Path("/Library/Fonts"),
        ):
            yield folder / name, cjk[code]
        yield Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"), 0
    else:
        yield (
            Path("/usr/share/fonts/truetype/dejavu")
            / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"),
            0,
        )


@lru_cache(maxsize=48)
def document_font(size, code="zh", bold=False):
    for path, index in font_files(code, bold):
        if path.is_file():
            try:
                return ImageFont.truetype(str(path), size, index=index)
            except OSError:
                continue
    if code in ("zh", "zh-Hant", "ja", "ko"):
        from languages import L

        raise OSError(L("请安装对应语言的字体，例如 Noto Sans CJK。"))
    return ImageFont.load_default(size=size)
