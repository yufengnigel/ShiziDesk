# 第三方依赖与模型

[MIT 许可](LICENSE)适用于映字舟 OCR 的自有源码。仓库通过 [requirements.txt](requirements.txt) 声明 Python 依赖，模型、第三方可执行文件和运行库由使用者另行安装。以下链接便于查找上游说明。分发含依赖的可执行程序时，请逐一核对实际版本附带的许可、署名与再分发条件，保留相应文件。

## 网页、扩展和 Android

三端的识别资源来自 [RapidOCR 模型许可与署名声明](https://github.com/RapidAI/RapidOCR/blob/main/python/MODEL_LICENSES.md)涵盖的 PP-OCR ONNX 模型。随包保留 [原始声明](web/licenses/rapidocr-models.txt)、Apache 2.0 许可及来源，模型权重未改动，字符表由内嵌元数据导出。浏览器使用 [ONNX Runtime Web](https://github.com/microsoft/onnxruntime/tree/v1.23.2/js/web)、React、React DOM、Scheduler 和 Lucide。Vite 注入的浏览器预加载兼容代码包含来自 Guy Bedford 的 es-module-shims 实现。[Vite 和该兼容代码的 MIT 声明](web/licenses/vite-modulepreload.txt)随三个客户端提供。构建时合并对应的[许可文件](web/licenses)及 npm 包内的原始声明，输出为 `notices.txt`，可在客户端“开源许可”中阅读。[依赖锁定文件](web/package-lock.json)记录前端依赖。Android 调用系统相机、文件选择器和 WebView。

中文书页示例节选自唐代杜甫《春夜喜雨》，由本机字体绘制。[名称、授权与版权反馈](docs/brand.md#中文说明)。

## 基础依赖

| 功能 | 上游与许可线索 |
| --- | --- |
| 桌面界面 | [Qt for Python](https://doc.qt.io/qtforpython-6/licenses.html) 的 PySide6 Essentials 与 Shiboken6。请按实际使用的 Qt 模块和授权方式核对 LGPL、GPL 或商业许可条款。 |
| 文字识别 | [RapidOCR ONNX Runtime](https://pypi.org/project/rapidocr-onnxruntime/1.4.4/) 和 [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) 的 PP-OCR 系列。基础识别文件由 RapidOCR 安装包提供，选装的[多语言识别模型](src/ocr-models.json)取自 [RapidAI/RapidOCR](https://modelscope.cn/models/RapidAI/RapidOCR)。 |
| 本地推理与计算 | [ONNX Runtime](https://github.com/microsoft/onnxruntime)、[NumPy](https://numpy.org/doc/stable/license.html)、[psutil](https://github.com/giampaolo/psutil)。 |
| 图像、录制与二维码 | [Pillow](https://pillow.readthedocs.io/en/stable/about.html#license)、[OpenCV Python](https://github.com/opencv/opencv-python#licensing)、[ZXing-C++](https://github.com/zxing-cpp/zxing-cpp)。分发二进制文件时还要检查实际使用的编解码组件。 |
| PDF 与 Office | [pypdfium2 与 PDFium](https://github.com/pypdfium2-team/pypdfium2#licensing)、[openpyxl](https://pypi.org/project/openpyxl/)、[python-docx](https://pypi.org/project/python-docx/)。 |
| 文字插件 | [quickjs-ng Python 包](https://pypi.org/project/quickjs-ng/) 与 [QuickJS-NG](https://github.com/quickjs-ng/quickjs)。Intel Mac 使用 [quickjs](https://pypi.org/project/quickjs/1.19.4/)。 |
| 翻译推理 | [CTranslate2](https://github.com/OpenNMT/CTranslate2) 与 [SentencePiece](https://github.com/google/sentencepiece)。 |

Python 解释器遵循 [Python 许可](https://docs.python.org/3/license.html)。示例渲染使用系统提供或用户安装的字体。仓库不提供字体文件。安装完成后，Windows 可用 `.\.venv\Scripts\python.exe -m pip list`，macOS 和 Linux 可用 `.venv/bin/python -m pip list` 查看实际安装的直接与间接依赖，并在各包的 `.dist-info` 目录中查看元数据和随附声明。

## 可选资源

| 资源 | 来源 |
| --- | --- |
| 蒙版修复 | [MI-GAN](https://github.com/Picsart-AI-Research/MI-GAN)，Picsart AI Research。选用 ONNX Pipeline 时请同时核对权重说明。 |
| 英中与中英翻译 | [Argos Translate 模型索引](https://github.com/argosopentech/argospm-index)。参考版本 1.9 的 README 将原始 OPUS-MT 模型归于 Jörg Tiedemann 和 Santhosh Thottingal，标明原模型采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。请保留所选模型包中的署名与说明。 |
| 文档视觉模型 | [PaddleOCR-VL-1.5-GGUF](https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.5-GGUF)，请参阅对应模型卡和许可。 |
| 视觉推理工具 | [llama.cpp](https://github.com/ggml-org/llama.cpp) 的各平台 CPU 工具及其配套运行库，需一并检查发行包内的第三方声明。 |

配置方法见[可选模型](docs/models.md)。外部文字处理服务由使用者自行选择，使用条件和费用以服务提供方的条款为准。
