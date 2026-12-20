"""Compile the optional desktop launcher for the current source checkout."""

import os
import plistlib
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def build_mac(root):
    """Create a Finder launcher alongside the checkout. Do not embed third-party binaries."""
    from PIL import Image

    target = root / "GlyphSkiff.app"
    if target.exists():
        raise SystemExit("GlyphSkiff.app already exists. Move it aside before rebuilding.")
    with TemporaryDirectory(dir=root) as work:
        app = Path(work) / target.name
        contents = app / "Contents"
        bin_dir = contents / "MacOS"
        resources = contents / "Resources"
        bin_dir.mkdir(parents=True)
        resources.mkdir()
        with Image.open(root / "docs/icon.png") as icon:
            icon.save(resources / "GlyphSkiff.icns", format="ICNS")
        manifest = {
            "CFBundleExecutable": "GlyphSkiff",
            "CFBundleName": "GlyphSkiff",
            "CFBundleDisplayName": "GlyphSkiff OCR",
            "CFBundleIconFile": "GlyphSkiff.icns",
            "CFBundleIdentifier": "io.github.yufengnigel.ShiziDesk",
            "CFBundleVersion": "2.3.1",
            "CFBundleShortVersionString": "2.3.1",
            "CFBundlePackageType": "APPL",
            "LSMinimumSystemVersion": "14.0",
            "NSHighResolutionCapable": True,
        }
        (contents / "Info.plist").write_bytes(plistlib.dumps(manifest))
        entry = bin_dir / "GlyphSkiff"
        entry.write_text(
            """#!/bin/sh
set -eu
cd "$(dirname "$0")/../../.."
exec "$PWD/.venv/bin/python" -B "$PWD/src/main.py" "$@"
""",
            encoding="utf8",
            newline="\n",
        )
        entry.chmod(0o755)
        app.rename(target)
    print(target.name)


def build_linux(root):
    """Create a freedesktop launcher bound to this checkout and interpreter."""

    def quoted(path):
        # Desktop entries handle string escapes first, then Exec argument escapes.
        value = str(path).replace("%", "%%")
        for char in ("\\", '"', "$", chr(96)):
            value = value.replace(char, "\\" + char)
        return '"' + value.replace("\\", "\\\\") + '"'

    if any(c in str(root) for c in "\n\r\t"):
        raise SystemExit("Use a folder without control characters.")
    entry = root / "GlyphSkiff.desktop"
    icon = str(root / "docs/icon.png").replace("\\", "\\\\")
    with entry.open("x", encoding="utf8", newline="\n") as stream:
        stream.write(
            "[Desktop Entry]\nType=Application\nName=GlyphSkiff OCR\nName[zh_CN]=映字舟 OCR\nName[zh_TW]=映字舟 OCR\n"
            f"Exec={quoted(root / '.venv/bin/python')} -B {quoted(root / 'src/main.py')}\n"
            f"Icon={icon}\nTerminal=false\nCategories=Office;Scanning;\n"
        )
    entry.chmod(0o755)
    print(entry.name)


def build():
    root = Path(__file__).resolve().parents[1]
    venv = root / ".venv"
    if sys.platform == "darwin" or sys.platform.startswith("linux"):
        if Path(sys.prefix).resolve() != venv or not (venv / "bin/python").is_file():
            raise SystemExit("Use .venv/bin/python tools/build_launcher.py from this project.")
        if sys.platform == "darwin":
            return build_mac(root)
        return build_linux(root)
    if Path(sys.prefix).resolve() != venv or not (venv / "Scripts/pythonw.exe").is_file():
        raise SystemExit(r"请先创建环境，然后执行 .\.venv\Scripts\python.exe tools\build_launcher.py")
    csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    if not csc.is_file():
        raise SystemExit("未找到 .NET Framework 4.x 的 C# 编译器，可直接使用 pythonw 启动。")

    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    sys.path.insert(0, str(root / "src"))
    from PySide6.QtWidgets import QApplication
    from ui import logo, pil

    app = QApplication([])
    target = root / "GlyphSkiff.exe"
    with TemporaryDirectory(dir=root) as work:
        icon = Path(work) / "icon.ico"
        pil(logo(256).toImage()).save(icon, format="ICO")
        output = Path(work) / target.name
        subprocess.run(
            [
                csc,
                "/nologo",
                "/target:winexe",
                "/platform:x64",
                "/optimize+",
                "/codepage:65001",
                "/reference:System.Windows.Forms.dll",
                f"/win32icon:{icon}",
                f"/out:{output}",
                root / "src/Launcher.cs",
            ],
            creationflags=subprocess.CREATE_NO_WINDOW,
            check=True,
        )
        output.replace(target)
    app.quit()
    print(target.name)


if __name__ == "__main__":
    build()
