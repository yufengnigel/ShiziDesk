"""Compile the optional Windows launcher for the current source checkout."""

import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def build():
    root = Path(__file__).resolve().parents[1]
    venv = root / ".venv"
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
    target = root / "ShiziDesk.exe"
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
