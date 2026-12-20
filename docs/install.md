# Installation · 安装指南

[English](../README.md) · [简体中文](../README.zh-CN.md) · [macOS](#macos) · [Windows](#windows) · [Linux](#linux) · [Launchers](#launchers)

Use 64-bit [Python 3.12](https://www.python.org/downloads/) and an unpacked source directory you can write to. Run each command from the folder that contains `requirements.txt`. To upgrade, create a new folder and virtual environment. Keep your old installation until you verify the new one.

从 [Releases](https://github.com/yufengnigel/ShiziDesk/releases) 下载源码，解压到有写入权限的目录。安装和启动命令都在包含 `requirements.txt` 的目录执行。建议将新版本解压到独立目录，重新创建虚拟环境。模型可按原目录结构复制，先保留旧版本。

## macOS

The CI targets are macOS 15 on Apple Silicon and Intel. Use a native 64-bit Python interpreter. The macOS packages in this release require macOS 14 or later. The Intel build selects different versions of ONNX Runtime, SentencePiece and QuickJS through the Python dependency markers.

```sh
python3.12 -c "import platform; print(platform.machine())"
python3.12 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: -r requirements.txt
.venv/bin/python src/main.py
```

- Expect `arm64` on Apple Silicon or `x86_64` on Intel. If you change architectures, create a new environment.
- Press `F6` with GlyphSkiff in front, or click **Capture screen**. Allow the program that launches GlyphSkiff in [System Settings → Privacy & Security → Screen & System Audio Recording](https://support.apple.com/guide/mac-help/control-access-to-screen-and-system-audio-recording-mchld6aa7d23/mac). Restart it after changing permission.
- To work without this permission, [copy a selection to the clipboard](https://support.apple.com/en-us/102646) with `Control+Shift+Command+4` and paste into GlyphSkiff with `Command+V`.

Apple 芯片请用 `arm64` Python，Intel 机型用 `x86_64`。点击“截图识别”或在窗口内按 `F6`。系统提示时，允许启动映字舟的程序录制屏幕，变更权限后重启该程序。也可以用 `⌃⇧⌘4` 框选并复制，再按 `⌘V` 粘贴。

## Windows

The Windows target is x64. The PowerShell commands use the virtual environment directly and do not require script activation.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\pythonw.exe src\main.py
```

Press `Ctrl+Alt+X` to capture. The app tries `Ctrl+Alt+Shift+X` if another program owns the default shortcut. Check the active shortcut in the sidebar.

Windows 默认截图快捷键为 `Ctrl+Alt+X`，冲突时自动尝试备用组合键。以左侧栏显示的按键为准。源码版与免安装版的个人设置、工作流目录相互独立。

## Linux

The tested distribution is Ubuntu 24.04 on x86-64 and ARM64. For a desktop session install the Qt runtime libraries, OpenGL libraries, virtual environment support and CJK fonts. Other distributions may use [different package names](https://doc.qt.io/qt-6/linux-requirements.html).

```sh
sudo apt-get update
sudo apt-get install python3.12-venv fonts-noto-cjk libgl1 libegl1 libxkbcommon0 \
  libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-shape0 \
  libxcb-xinerama0 libxcb-randr0 libsm6 libxrender1 libglib2.0-0t64
python3.12 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: -r requirements.txt
.venv/bin/python src/main.py
```

- **X11** supports the in-window `F6` shortcut. Select an area manually.
- **Wayland** users can take a screenshot with the desktop's capture tool and use **Paste screenshot**, `Ctrl+V` or **Import**. Direct recording and scrolling capture are hidden in this mode.

Ubuntu 24.04 请先安装上述依赖。X11 桌面可在映字舟窗口内按 `F6` 框选，Wayland 请用系统截图工具，再粘贴或导入图片。Wayland 模式下不显示录屏与长截图按钮。

## Launchers

After installing the dependencies, you can create a launcher next to the source directory.

| Platform | Command | Generated file |
| --- | --- | --- |
| macOS | `.venv/bin/python tools/build_launcher.py` | `GlyphSkiff.app` |
| Linux | `.venv/bin/python tools/build_launcher.py` | `GlyphSkiff.desktop` |
| Windows | `.\.venv\Scripts\python.exe tools\build_launcher.py` | `GlyphSkiff.exe` |

The Mac app opens from Finder. The Linux desktop entry records the absolute checkout path. Windows compilation uses the .NET Framework 4.x C# compiler. If an existing Mac or Linux launcher needs replacing, move it aside first. Moving a project requires a new virtual environment and launcher.

启动器依赖项目目录中的源码和虚拟环境，不能单独复制到其他电脑。Mac 版可从 Finder 打开。本项目目前没有提供签名或公证的独立安装包。

## Data and troubleshooting

| System | Workflow and plugin library |
| --- | --- |
| macOS | `~/Library/Application Support/ShiziDeskOSS/library.json` |
| Windows | `%LOCALAPPDATA%\ShiziDeskOSS\library.json` |
| Linux | `$XDG_DATA_HOME/ShiziDeskOSS/library.json` or `~/.local/share/ShiziDeskOSS/library.json` |

- For optional OCR packs see [Language setup](languages.md). The application stores downloaded weights in `models/ocr` in the checkout. Select a document language before retrying a scan.
- The sample quote and translated text overlays need CJK fonts. The application uses system fonts. Install the corresponding language fonts if needed.
- A multi-page job waits for an idle queue and at least 8 GiB of available memory. Windows commit usage must stay below 80%. On macOS and Linux the check uses physical memory utilization. If the machine cannot meet the threshold, process one page at a time.
- To diagnose a startup issue, run the Python command in your terminal. On Windows use `.\.venv\Scripts\python.exe src\main.py`. Remove local paths, credentials and document content before sharing an error report.
