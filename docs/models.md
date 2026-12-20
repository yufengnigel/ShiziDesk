# 可选模型

基础 OCR 使用 `rapidocr-onnxruntime` 安装包中的识别权重，二维码使用 ZXing-C++ 与 OpenCV。完成[快速开始](../README.zh-CN.md#快速开始)后即可使用这两项功能。

其他模型按需安装。下列路径均相对于项目根目录，`models` 与 `src` 同级。可以只安装某一项或某一个翻译方向。模型目录默认不提交到 Git。

```text
models/
├── ocr/                    # 扩展 OCR 模型，由程序或下载工具管理
├── migan.onnx
├── en_zh/
│   ├── sentencepiece.model
│   └── model/
│       ├── config.json
│       ├── model.bin
│       └── shared_vocabulary.json
├── zh_en/                  # 目录结构与 en_zh 相同
└── vision/
    ├── llama-mtmd-cli.exe   # macOS / Linux 使用 llama-mtmd-cli
    ├── *.dll                # macOS / Linux 使用对应平台的运行库
    ├── PaddleOCR-VL-1.5.gguf
    └── PaddleOCR-VL-1.5-mmproj.gguf
```

## Model setup

The base installation covers Chinese, English and QR codes. Use the language selector or run `.venv/bin/python tools/fetch_ocr.py all` on macOS or Linux to install the six optional recognition models. Windows commands are below. See the [language table](languages.md#ocr-language-codes) to install only the packs you need.

Translation and image repair use separate files. For document vision, supply the platform-specific CPU build of `llama-mtmd-cli` and its libraries under `models/vision`. On Windows the executable is `llama-mtmd-cli.exe`. The GGUF files can be selected in **Models**. Optional vision and translation runtimes are outside the cross-platform test suite.

## 识别语言

点击左侧语言按钮，选择 **识别语言 → 下载模型 → 保存设置**。也可从项目根目录运行以下任一命令。

```powershell
.\.venv\Scripts\python.exe tools\fetch_ocr.py ja ko es
.\.venv\Scripts\python.exe tools\fetch_ocr.py all
```

第一条安装日语、韩语和西班牙语所需的三个模型。第二条下载全部六个扩展模型，共约 54.8 MB。下载和使用时会核对 SHA-256。离线部署可按[文件清单](../src/ocr-models.json)将对应的 ONNX 文件放入 `models/ocr`，保留文件名。版本来自 [RapidOCR 的模型目录](https://github.com/RapidAI/RapidOCR/blob/main/python/rapidocr/default_models.yaml)，下载地址固定到 ModelScope 上的 v3.10.0。参见[语言与模型对应表](languages.md#ocr-language-codes)。

## 本地翻译

1. 打开 [Argos Translate 模型索引](https://github.com/argosopentech/argospm-index/blob/main/index.json)，查找 `from_code` 和 `to_code` 对应的条目。参考版本为 `1.9`，英译中为 `en → zh`，中译英为 `zh → en`。
2. 从条目中的下载地址获取对应的 `.argosmodel` 压缩文件，以 ZIP 格式解压。将包含 `sentencepiece.model` 和 `model` 的那层目录放到对应方向的位置。保留包内的说明、署名与许可文件。
3. 打开一张已识别的图片，在 **本地翻译** 中选择“仅翻译文字”或“原位翻译图片”。请确认方向与原文一致。

## 智能擦除

使用 [MI-GAN 官方仓库的 For Developers 小节](https://github.com/Picsart-AI-Research/MI-GAN#for-developers)提供的 MI-GAN-512-Places2 ONNX **Pipeline**，保存为 `models/migan.onnx`。程序会提供 RGB 图像及灰度蒙版。普通生成器权重的接口与此不同。

没有安装 MI-GAN 时，**智能擦除** 默认选择“快速修复”。涂抹时保留周边背景，便于插值修复。

## 视觉识别

1. 从 [llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b13519) 获取适用于本机架构的 CPU 版本。参考版本为 `b13519`。Windows 将 `llama-mtmd-cli.exe` 和同一发行包的配套 DLL 放入 `models/vision`。macOS 和 Linux 在这里使用同名无扩展名的可执行文件及配套运行库。
2. 从 [PaddleOCR-VL-1.5-GGUF 官方文件列表](https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.5-GGUF/tree/cc977c16989848c264d813ec1705cb181b7a21ee) 获取同一版本的语言模型和 `mmproj` 文件。按上面的文件名保存。也可以在 **模型 → 选择 GGUF 目录** 中指定这两个文件所在的本机目录。程序始终从默认的 `models/vision` 启动推理工具。
3. 打开一张文档图，在 **视觉识别** 中选择任务。该模式使用 CPU，处理较大图片可能需要更长时间。若推理超时，可缩小选区再试。

## 检查安装

重启应用，在左侧 **模型** 查看文件状态。存在文件只代表满足基本路径检查。**校验 OCR、翻译和修复模型** 会把已安装的对应文件与 [SHA-256 参考值](../src/model-checks.json) 比对。版本不同可能导致摘要不同。视觉权重和运行库请另行核对发布方提供的校验信息。
