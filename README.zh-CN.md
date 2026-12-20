<p align="center">
  <img src="docs/icon.png" width="84" height="84" alt="GlyphSkiff">
</p>

<h1 align="center">映字舟 OCR · GlyphSkiff</h1>

<p align="center">
  <strong>把截图、扫描件和 PDF 变成可编辑的文字与表格。</strong><br>
  网页、桌面、浏览器扩展和 Android 本机识别 · 8 种界面语言 · 24 种 OCR 语言
</p>

<p align="center">
  <a href="https://github.com/yufengnigel/ShiziDesk/actions/workflows/desktop.yml"><img src="https://github.com/yufengnigel/ShiziDesk/actions/workflows/desktop.yml/badge.svg?branch=main" alt="Desktop checks"></a>
  <a href="https://github.com/yufengnigel/ShiziDesk/releases"><img src="https://img.shields.io/github/v/release/yufengnigel/ShiziDesk?color=5748de" alt="GitHub release"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.12-3572A5" alt="Python 3.12"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-16836B" alt="MIT license"></a>
</p>

<p align="center">
  <a href="README.md">English</a> · <strong>简体中文</strong> · <a href="docs/languages.md#繁體中文">繁體中文</a> ·
  <a href="docs/languages.md#日本語">日本語</a> · <a href="docs/languages.md#한국어">한국어</a> ·
  <a href="docs/languages.md#español">Español</a> · <a href="docs/languages.md#français">Français</a> ·
  <a href="docs/languages.md#deutsch">Deutsch</a>
</p>

[快速开始](#快速开始) · [平台支持](#平台支持) · [语言与模型](docs/languages.md) · [命令行与本机 API](docs/api.md) · [更新记录](CHANGELOG.md) · [旧版升级](docs/brand.md#中文说明)

## 选择使用方式

| 平台 | 入口 | 适用场景 |
| --- | --- | --- |
| **网页版** | **[直接打开映字舟](https://yufengnigel.github.io/ShiziDesk/)** | 拖入图片或粘贴截图即可识别、校对和复制，无需安装或注册。 |
| Chrome / Edge | [下载扩展 ZIP](https://github.com/yufengnigel/ShiziDesk/releases/download/v2.3.1/GlyphSkiff-2.3.1-Chrome-Edge.zip) | 网页框选、右键识别图片。[解压加载方法](docs/clients.md#chrome-和-edge-扩展)。 |
| Android 9+ | [下载测试 APK](https://github.com/yufengnigel/ShiziDesk/releases/download/v2.3.1/GlyphSkiff-2.3.1-Android-test.apk) | 拍照、从相册选图或从其他应用分享图片。[安装要求](docs/clients.md#android-测试版)。 |
| Windows / macOS / Linux | [安装桌面版](#快速开始) | 截图、PDF、二维码、表格、Office 导出、批量处理和本机 API。 |

图片在本机处理。网页版首次使用时下载所选模型，扩展和 Android 测试包已含全部识别语言。[使用说明与隐私](docs/clients.md#使用说明) · [下载与校验](https://github.com/yufengnigel/ShiziDesk/releases/tag/v2.3.1)

![映字舟 OCR 将左侧的设备配件报价单识别为右侧可编辑的五列表格](docs/workbench.png)

## 桌面版功能

- **截图取字与校对**。框选区域、拖入图片或导入 PDF，直接在原图上选字。识别结果可以合并断行、逐格校对，导出为 Excel、Word、Markdown 或纯文本。
- **二维码识别**。单独扫码时显示解码内容，图片中的正文与二维码分开保留。程序不会自动打开识别出的链接。
- **批量处理**。选择 PDF 页码，提取编号、日期等字段，保存去重、格式整理和文字插件组成的工作流。
- **本机调用**。通过命令行处理单个文件，或在其他应用中调用带令牌验证的本机 API。

## 快速开始

准备 **64 位 Python 3.12**。[下载发布页的源码 ZIP](https://github.com/yufengnigel/ShiziDesk/releases/latest) 并解压，或使用 Git 克隆仓库。

```sh
git clone https://github.com/yufengnigel/ShiziDesk.git
cd ShiziDesk
```

在包含 `requirements.txt` 的目录中，按操作系统选择下面一组命令。初次安装需要联网。基础依赖已含中英文识别和二维码解码。

### macOS 和 Linux

Ubuntu 请先安装[桌面依赖和字体](docs/install.md#linux)。Mac 请使用与处理器架构匹配的 Python。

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

**第一次识别**可以直接拖入图片，或点击首页的“识别示例”。打开“表格”，双击单元格校对内容，再导出 Excel。

## 平台支持

| 系统 | 已测试架构 | 截图方式 | 可在本机生成 |
| --- | --- | --- | --- |
| [macOS](docs/install.md#macos) | Apple 芯片、Intel | 窗口内按 `F6`，首次截图需允许录屏 | `GlyphSkiff.app` |
| [Windows](docs/install.md#windows) | x64 | 全局快捷键 `Ctrl+Alt+X`，冲突时尝试 `Ctrl+Alt+Shift+X` | `GlyphSkiff.exe` |
| [Ubuntu Linux](docs/install.md#linux) | x64、ARM64 | X11 窗口内按 `F6`，Wayland 用系统截图后粘贴 | `GlyphSkiff.desktop` |

[自动测试](https://github.com/yufengnigel/ShiziDesk/actions/workflows/desktop.yml)覆盖合成图片与 PDF 识别、二维码解码、离屏界面交互等。系统录屏授权、多显示器截图与录制效果需要在真实桌面环境验证。自动吸附窗口与自动滚动使用 Windows 专用接口，macOS 和 X11 可手动滚动拼接。

GitHub 桌面版提供源码。安装依赖后可[生成桌面启动器](docs/install.md#launchers)，请保留同一目录下的 `.venv` 和 `src`。

## 语言和可选模型

点击侧栏的 **简体中文 · OCR ZH+EN**。例如保留简体中文界面，将识别语言切换为日语。首次使用时点击“下载模型”，再点“保存设置”。需要重读当前图片时点击“重新识别”。

- [24 种识别语言](docs/languages.md#ocr-language-codes)需要手动选择。六个扩展模型合计约 55 MB，共用同一模型的语言只需下载一次，程序按[校验清单](src/ocr-models.json)检查文件。
- [中英互译、智能擦除、文档视觉识别](docs/models.md)使用独立的可选模型。基础识别、表格整理与二维码解码可在安装完成后离线使用。

## 隐私与使用限制

- 剪贴板历史默认关闭。会话中的图片、识别结果和编辑不会自动保存，退出前请导出。
- 外部文字处理需要自行配置服务，确认后才会发送本页文字和指令。密钥只在本次运行中保留。
- 单张图片上限为 4,000 万像素，单份 PDF 上限为 1,000 页。多页任务按可用内存和队列状态串行处理。资源不足时可单独选择一页识别。
- 票据金额、型号、日期和二维码链接建议逐项核对。

## 参与开发

参考[贡献指南](CONTRIBUTING.md)进行测试和翻译。提交[问题反馈](https://github.com/yufengnigel/ShiziDesk/issues/new/choose)时请使用可复现的合成样例。

## 许可

自有源码采用 [MIT 许可](LICENSE)。依赖、字体、模型及推理工具适用[各自的许可](THIRD_PARTY.md)。

[名称变更、升级与版权反馈](docs/brand.md#中文说明)
