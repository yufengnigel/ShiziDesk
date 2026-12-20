<p align="center">
  <img src="docs/icon.png" width="84" height="84" alt="GlyphSkiff">
</p>

<h1 align="center">GlyphSkiff OCR · 映字舟</h1>

<p align="center">
  <strong>Turn screenshots, scans and PDFs into editable text and tables.</strong><br>
  On-device OCR for web, desktop, browser extensions and Android · 8 interface languages · 24 OCR languages
</p>

<p align="center">
  <a href="https://github.com/yufengnigel/ShiziDesk/actions/workflows/desktop.yml"><img src="https://github.com/yufengnigel/ShiziDesk/actions/workflows/desktop.yml/badge.svg?branch=main" alt="Desktop checks"></a>
  <a href="https://github.com/yufengnigel/ShiziDesk/releases"><img src="https://img.shields.io/github/v/release/yufengnigel/ShiziDesk?color=5748de" alt="GitHub release"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.12-3572A5" alt="Python 3.12"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-16836B" alt="MIT license"></a>
</p>

<p align="center">
  <strong>English</strong> · <a href="README.zh-CN.md">简体中文</a> · <a href="docs/languages.md#繁體中文">繁體中文</a> ·
  <a href="docs/languages.md#日本語">日本語</a> · <a href="docs/languages.md#한국어">한국어</a> ·
  <a href="docs/languages.md#español">Español</a> · <a href="docs/languages.md#français">Français</a> ·
  <a href="docs/languages.md#deutsch">Deutsch</a>
</p>

[Get started](#get-started) · [Platform support](#platform-support) · [OCR languages](docs/languages.md) · [CLI and API](docs/api.md) · [Changelog](CHANGELOG.md) · [Upgrade from ShiziDesk](docs/brand.md)

## Choose your app

| Platform | Start here | What it does |
| --- | --- | --- |
| **Web** | **[Open GlyphSkiff](https://yufengnigel.github.io/ShiziDesk/)** | Drop or paste a picture and edit the text. No account or installation required. |
| Chrome / Edge | [Download extension ZIP](https://github.com/yufengnigel/ShiziDesk/releases/download/v2.3.1/GlyphSkiff-2.3.1-Chrome-Edge.zip) | Capture a region or right-click an image. [Load unpacked](docs/clients.md#chrome-and-edge). |
| Android 9+ | [Download test APK](https://github.com/yufengnigel/ShiziDesk/releases/download/v2.3.1/GlyphSkiff-2.3.1-Android-test.apk) | Use the system camera, pick a photo or share an image. [Requirements](docs/clients.md#android-test-apk). |
| Windows / macOS / Linux | [Desktop setup](#get-started) | Screenshots, PDF, QR codes, editable tables, Office export, batch processing and a local API. |

Images are processed on your device. The web version loads the selected models on first use. The extension and Android test package include all OCR languages. [Client guide and privacy](docs/clients.md) · [Release checksums](https://github.com/yufengnigel/ShiziDesk/releases/tag/v2.3.1)

![GlyphSkiff showing a Chinese parts quote alongside its editable five-column table in the English interface](docs/workbench-en.png)

## Desktop features

- **Check a document side by side.** Select text directly on the image, correct a table cell, then export to Excel, Word, Markdown or plain text.
- **Read a QR code without opening its link.** Keep the decoded content separate from surrounding text.
- **Process repeat jobs.** Choose PDF pages, extract named fields, or save a workflow that cleans and formats the results.
- **Use another app.** Recognize a single file from the command line or send an image to the authenticated local HTTP API.

## Get started

Use **64-bit CPython 3.12**. [Download the source ZIP](https://github.com/yufengnigel/ShiziDesk/releases/latest) and extract it, or clone the repository.

```sh
git clone https://github.com/yufengnigel/ShiziDesk.git
cd ShiziDesk
```

Run the commands for your operating system from the directory containing `requirements.txt`. Initial installation needs internet access. The base package includes Chinese and English OCR and QR decoding.

### macOS and Linux

On Ubuntu, install the [desktop libraries and fonts](docs/install.md#linux) first. On a Mac, use a Python build matching your processor.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: -r requirements.txt
.venv/bin/python src/main.py
```

### Windows

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\pythonw.exe src\main.py
```

**First scan.** Drop an image onto the window. To read Japanese, for example, click **English · OCR ZH+EN** in the sidebar, select **日本語** under **OCR language**, download the model and save. Click **Rescan** to update an open image. The interface language is independent of the document language.

## Platform support

| System | Tested CPU | Screen capture | Local launcher |
| --- | --- | --- | --- |
| [macOS](docs/install.md#macos) | Apple Silicon, Intel | In-window `F6` with screen recording permission | `GlyphSkiff.app` |
| [Windows](docs/install.md#windows) | x64 | Global `Ctrl+Alt+X` | `GlyphSkiff.exe` |
| [Ubuntu Linux](docs/install.md#linux) | x64, ARM64 | In-window `F6` on X11. Paste a system screenshot on Wayland | `GlyphSkiff.desktop` |

[Desktop checks](https://github.com/yufengnigel/ShiziDesk/actions/workflows/desktop.yml) run offline OCR on generated images and a PDF, decode QR codes and exercise the interface offscreen. Interactive capture, OS permissions and recording depend on the desktop session. Window snapping and automatic scrolling use Windows APIs. For macOS and X11 use manual scrolling.

Desktop releases contain **source code**. [Build a local launcher](docs/install.md#launchers) after installing the dependencies. Keep the launcher, `src` and `.venv` together.

## Models and privacy

- Choose an [OCR language](docs/languages.md#ocr-language-codes) manually. Six optional packs total about 55 MB. The downloader verifies each file against the [SHA-256 manifest](src/ocr-models.json). Recognition works offline once the selected pack is installed.
- [Optional models](docs/models.md) add Chinese–English translation, image repair and document vision. These are separate from the OCR language packs.
- Clipboard history starts off. Export work before closing the app. An optional external text service receives the current text and instructions only when configured and confirmed by the user.

## Development

For the web, extension and Android builds, see [Build from source](docs/clients.md#build-from-source). See [Contributing](CONTRIBUTING.md) for tests and translation guidelines. [Report a bug](https://github.com/yufengnigel/ShiziDesk/issues/new/choose) with a small synthetic example.

## License

GlyphSkiff's own code is available under the [MIT License](LICENSE). [Dependencies, fonts and model weights](THIRD_PARTY.md) have their own terms.

[Name change, upgrades and copyright questions](docs/brand.md)
