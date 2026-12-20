# GlyphSkiff for web, Chrome, Edge and Android

[简体中文](#使用说明) · [Open the web app](https://yufengnigel.github.io/ShiziDesk/) · [Downloads and checksums](https://github.com/yufengnigel/ShiziDesk/releases/tag/v2.3.1) · [Build from source](#build-from-source)

All three clients share the same image reader. Select the language of the image, choose a file or try a sample, correct the text and copy it or save a TXT file. The globe changes the interface language independently. [24 OCR languages](languages.md#ocr-language-codes) and eight interface translations are included.

![Editable text and detected regions in the English web app](web-en.png)

## Web

Open [GlyphSkiff](https://yufengnigel.github.io/ShiziDesk/) in a current Chrome or Edge browser. Drop an image, paste with **Ctrl+V** or **⌘V**, or use **Choose image**. On a phone, tap **Camera** or **Gallery**. The site uses a local WebAssembly runtime. The first Chinese/English recognition fetches about 27.6 MB of runtime and model data. Other languages load on demand. Once the site and a language have been cached, they can be reused offline in the same browser. Clearing site data removes that cache.

## Chrome and Edge

1. Download the [extension ZIP](https://github.com/yufengnigel/ShiziDesk/releases/download/v2.3.1/GlyphSkiff-2.3.1-Chrome-Edge.zip) and extract it to a permanent folder.
2. Visit `chrome://extensions` or `edge://extensions`. Turn on **Developer mode**, select **Load unpacked** and choose the directory containing `manifest.json`. Keep that folder in place.
3. Pin GlyphSkiff to the toolbar. Click its icon on an ordinary web page and drag across the text. Press **Esc** to cancel. You can also right-click an image and choose **Read image with GlyphSkiff**. A new local tab opens for editing.
4. To assign a keyboard shortcut use `chrome://extensions/shortcuts` or `edge://extensions/shortcuts`. Check the shortcut actually assigned by your browser.

The extension uses Manifest V3 and requests `activeTab`, `scripting` and `contextMenus`. A gesture enables selection on the current page. An image restricted by cross-origin rules can be read from its visible pixels or selected by hand. Scroll it fully into view first. Browser settings, extension stores, some frames and protected content can block capture. Paste a screenshot in the web app in that case. No persistent site access is required.

## Android test APK

On Android 9 or later, install the [signed test APK](https://github.com/yufengnigel/ShiziDesk/releases/download/v2.3.1/GlyphSkiff-2.3.1-Android-test.apk) and use a recent Android System WebView with WebAssembly SIMD and OffscreenCanvas support. This package is distributed through GitHub, outside the app stores. Verify its SHA-256 against the release assets. The app identifier is `io.github.yufengnigel.shizidesk`.

- **Camera** opens the system camera. Confirm the picture to read it.
- **Gallery** opens the system image picker. You can also share one image from another app to **GlyphSkiff OCR**.
- Use **Copy text** or **Save TXT** to keep your result before leaving the workbench. The Android app embeds its own assets and requests no internet or broad photo-library permission.

## Scope and privacy

The three clients process one raster image at a time, up to 20 MB. Use PNG, JPEG, WebP, BMP or GIF (first frame). Very large images are scaled to a maximum long edge of 2,680 pixels. A single run reads up to 240 regions. Crop small or densely printed text into separate images. The language selector is manual. Review important numbers and names. PDF, QR code decoding, tables and Office export are available in the [desktop application](../README.md#get-started).

The app does not upload images or recognized text. The website host receives ordinary requests for program files and model assets. The web app remembers the interface and recognition language, with no persistent OCR history. Your browser and system manage downloads, the clipboard and file pickers. Bundled models, runtime and component notices are available under **Licenses**.

## 使用说明

[在线打开映字舟](https://yufengnigel.github.io/ShiziDesk/) · [下载 Chrome / Edge 扩展](https://github.com/yufengnigel/ShiziDesk/releases/download/v2.3.1/GlyphSkiff-2.3.1-Chrome-Edge.zip) · [下载 Android 测试 APK](https://github.com/yufengnigel/ShiziDesk/releases/download/v2.3.1/GlyphSkiff-2.3.1-Android-test.apk)

![映字舟网页版中的会议便签、文字定位框和可编辑识别结果](web-zh.png)

### 网页版

用新版 Chrome 或 Edge 打开网页，拖入图片、粘贴截图，或者点击“选择图片”。手机浏览器可以选择拍照或相册。首次中英文识别需要下载约 27.6 MB 的推理组件与模型，其他语言按需加载。在同一浏览器完成缓存后，可离线使用已加载的语言。清除网站数据会清除缓存。

### Chrome 和 Edge 扩展

1. 下载 ZIP，解压到准备长期保留的目录。
2. 打开 `chrome://extensions` 或 `edge://extensions`，开启“开发者模式”，点击“加载已解压的扩展程序”，选中包含 `manifest.json` 的目录。
3. 将映字舟固定在工具栏。打开普通网页，点击映字舟图标，拖动框选要识别的内容。按 **Esc** 可以取消。也可以在图片上右键选择“映字舟 · 识别图片文字”。结果会在本地扩展标签页中打开。
4. 快捷键可在 `chrome://extensions/shortcuts` 或 `edge://extensions/shortcuts` 中自行设置，以浏览器实际分配为准。

扩展仅在触发操作时读取当前页。遇到无法直接读取的跨域图片，会尝试截取可见区域或转为手动框选。请先把目标图片滚动到可见范围。浏览器内部页面、扩展商店、部分内嵌页面和受保护内容可能限制截取，此时可自行截图并粘贴到网页版。

### Android 测试版

支持 Android 9 及以上版本，需使用支持 WebAssembly SIMD 和 OffscreenCanvas 的较新 Android System WebView。安装前请核对发布页中的 SHA-256。安装包由 GitHub 分发，未上架应用商店。

- 点击“拍照”调用系统相机，确认后识别。点击“相册”调用系统图片选择器。
- 在其他应用中分享一张图片，选择“映字舟 OCR”，即可进入识别界面。
- 点击“复制文字”或下载图标保存 TXT。APK 自带模型，无需联网权限，也无需读取整个相册。

### 识别范围与隐私

三端共用 8 种界面语言及 24 种 OCR 语言。右上角的地球图标切换界面语言，识别语言按图片内容手动选择。单次识别一张不超过 20 MB 的 PNG、JPEG、WebP、BMP 或 GIF 图片，动图取第一帧。长边超过 2680 像素会缩小，每次最多处理 240 个文字区域。密集小字建议分段截图，重要数字需校对。PDF、二维码、表格和 Office 导出请使用[桌面版](../README.zh-CN.md#快速开始)。

图片和识别文本在本机处理。网站托管方会收到程序资源和模型请求。应用记住语言选择，不保存识别历史。退出前请复制或导出结果。剪贴板、文件选择器和下载记录由系统或浏览器管理。“开源许可”收录实际随包分发的模型和运行库声明。

## Build from source

Use an existing desktop Python environment with the six optional models installed. Run these commands from the repository root with that environment active, Node.js 22.13+ and npm.

```sh
python tools/fetch_ocr.py all
python web/prepare.py
npm ci --prefix web --ignore-scripts
npm test --prefix web
npm run build --prefix web
python web/package_extension.py
npm run preview --prefix web
```

For an optional browser test, install Python Playwright and Chromium in a separate QA environment with CJK fonts and run `python web/tests/browser.py` after building. Set `SHIZI_BROWSER` to `chrome` or `msedge` to use an installed browser instead.

Serve `web/dist/` at a static HTTPS origin or on localhost. Use a server that maps `.mjs` to JavaScript and `.wasm` to `application/wasm`. Keep the entire directory, including the service worker. Load `web/build/extension/` as an unpacked extension. Model files are copied only after checksum verification. The deployment branch contains generated assets, while source changes belong on `main`.

For Android, set `JAVA_HOME` to JDK 17 and `ANDROID_HOME` to an SDK with platform 35 and Build Tools 35.0.0. Run `python android/build.py`. The script signs a test APK with a project-specific local key under the user's Android configuration directory and checks its signature. Protect the key and password and keep them outside the repository. APK updates require the same signer. Both packages are written to `release/`. The [Android emulator workflow](../.github/workflows/android.yml) takes a deployed `gh-pages` commit and builds a separate APK with an ephemeral key.
