# 拾字 OCR · ShiziDesk

**在 Windows 上把截图、扫描件和 PDF 变成可编辑的文字与表格。** 支持 **8 种界面语言、24 种 OCR 语言**。安装基础依赖就能离线识别中文、英文和二维码，其他语种可在程序内按需下载。图片识别在本机 CPU 上完成。

[English](docs/languages.md#english) · [日本語](docs/languages.md#日本語) · [한국어](docs/languages.md#한국어) · [Español](docs/languages.md#español) · [Français](docs/languages.md#français) · [Deutsch](docs/languages.md#deutsch) · [繁體中文](docs/languages.md#繁體中文)

[快速开始](#快速开始) · [可选模型](docs/models.md) · [命令行与本机 API](docs/api.md) · [第三方组件](THIRD_PARTY.md) · [MIT 许可](LICENSE)

![拾字 OCR 的工作台。左侧为示例报价单，右侧为可编辑的五列表格。](docs/workbench.png)

## 快速开始

使用 Windows x64、64 位 CPython 3.12 和 PowerShell。按下面的命令从源码启动 2.1.0。第一次安装需要联网下载 Python 依赖和基础 OCR 权重。

```powershell
git clone https://github.com/yufengnigel/ShiziDesk.git
Set-Location ShiziDesk
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\pythonw.exe src\main.py
```

如果使用 GitHub 的 **Download ZIP**，解压后在包含 `requirements.txt` 的目录打开 PowerShell，从创建环境那行开始执行。这里的 ZIP 是源码，需安装依赖后运行。

第一次使用时，点首页的 **识别示例**。程序会绘制一张报价单并现场识别。打开 **表格**，双击单元格可以校对数据，然后导出 Excel。样例使用 Windows 的微软雅黑字体，缺少中文字体时请先安装简体中文的补充字体。

### 选择语言

点击左侧显示 **简体中文 · OCR ZH+EN** 的按钮。界面语言和识别语言可以分开选，例如保留中文菜单，把识别语言改为日语。首次使用新模型时点击 **下载模型**，完成后 **保存设置**。新任务会使用所选语言，已有文字和表格保留原样。如需用新模型重读当前图片，点击 **重新识别**。

识别语言需要手动选择。六个扩展模型共约 54.8 MB，多种文字可共用同一模型。请参阅[全部语言与离线安装](docs/languages.md)。本地翻译仍支持中文与英文互译。

### 常用操作

| 场景 | 操作 |
| --- | --- |
| 截图取字 | 按 `Ctrl + Alt + X` 框选，也可拖入图片、粘贴或导入 PDF。默认快捷键冲突时会尝试 `Ctrl + Alt + Shift + X`，当前按键显示在侧栏。 |
| 扫码 | 单独截取二维码时，结果区会显示解码内容。图文混排时可通过“二维码”按钮查看，程序不会自动访问链接。 |
| 整理文档 | 在原图上选字，复制、合并行或提取指定字段。支持 TXT、Markdown、Word、Excel 和结构化文档排版。 |
| 处理多页材料 | 可选 PDF 页码，支持暂停、继续和停止串行队列。已完成的结果保留在当前会话。 |
| 说明与演示 | 使用滚动长截图、置顶贴图、箭头与马赛克标注，或录制 MP4 和 GIF。 |
| 重复处理 | 在工作流中组合去重、清理空白、模板提取和 JavaScript 文字插件，也可启动[本机 API](docs/api.md)。 |

**可选模型**支持本地中英互译、在图片原位替换译文、MI-GAN 擦除和 PaddleOCR-VL 文档、公式、图表与印章识别。权重和视觉推理工具需按[模型安装说明](docs/models.md)单独准备。快速修复使用 OpenCV，可直接使用。

## 数据和运行限制

- 剪贴板历史默认关闭。启用后只记录新内容，关闭记录或退出程序会清空历史。关闭前请导出需要保留的识别结果。
- 外部文字处理需要自行配置服务、选择处理指令并确认发送。该功能会将当前文字和指令交给所选服务，密钥只在本次运行中保留。请勿发送敏感材料。
- 用户插件和工作流保存在 `%LOCALAPPDATA%\ShiziDeskOSS\library.json`。只导入来自可信来源的插件。
- 单张图片上限 4,000 万像素，单份 PDF 上限 1,000 页。多页队列会等待至少 8 GiB 可用内存且系统提交率低于 80%。内存较少时可单独选择一页识别。
- 有线表格更容易识别。票据金额、型号、日期和二维码链接建议逐项核对。

## 开发与测试

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe src\main.py --self-test
.\.venv\Scripts\python.exe tests\qr_check.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

前两组界面测试使用 Qt 离屏环境和程序生成的样例。报告写入 `evidence\self-test.json` 与 `evidence\qr-check.json`。单元测试覆盖工作流、表格转换、模型状态、队列调度、语言切换和本机 API。安装全部语言包和所需的 Windows 字体后，可运行 `.\.venv\Scripts\python.exe tests\ocr_samples.py`，逐个检查 24 种语言的合成样例。

**可选桌面入口**。运行 `.\.venv\Scripts\python.exe tools\build_launcher.py` 会调用 .NET Framework 4.x 的 C# 编译器生成 `ShiziDesk.exe`。双击即可从当前目录启动。请将它与 `src`、`.venv` 放在一起，移动项目后需重新创建虚拟环境。

提交问题时请写明 Windows 与 Python 版本、复现步骤和预期结果。建议使用能复现问题的合成图片，去掉真实姓名、证件、访问凭据和有效二维码。

## 许可

拾字 OCR 的自有源码使用 [MIT License](LICENSE)，允许商用、修改和闭源分发。分发软件或其实质性部分时，请保留版权声明和许可声明。Python 依赖、模型和推理工具使用[各自的许可](THIRD_PARTY.md)。
