# GlyphSkiff OCR · 映字舟 OCR

[中文说明](#中文说明) · [Web app](https://yufengnigel.github.io/ShiziDesk/) · [Releases](https://github.com/yufengnigel/ShiziDesk/releases)

## Updating from ShiziDesk

Version 2.3.1 introduces the name **GlyphSkiff OCR** in English and **映字舟 OCR** in Chinese. The GitHub repository and website keep their existing addresses. Older releases retain their original names.

| Client | Update |
| --- | --- |
| Web | Keep your bookmark. Save any text you need, then close all open tabs for the app and reopen it online. Language preferences remain in the same browser profile. Models may download again on first use. |
| Chrome and Edge | Save your results. Extract the new ZIP to a temporary folder. Back up the old extension directory, then replace its contents with the new files. Keep the original path and choose **Reload** on the extensions page. |
| Android | Install the test APK over the official 2.3.0 test build. Both use the same application ID and signing key. An independently signed build cannot update the published APK in place. |
| Desktop | Follow the [installation guide](install.md). Rebuild the launcher and update your shortcut to `GlyphSkiff.exe`, `GlyphSkiff.app` or `GlyphSkiff.desktop`. The settings and library paths stay the same. |

## Attribution and project identity

You can use the names to identify this project and describe compatibility. Please identify the publisher of a fork clearly and avoid suggesting that a third-party build is an official release. This guidance does not change the [MIT license](../LICENSE) for the original code. Retain its copyright and permission notices. [Third-party components](../THIRD_PARTY.md) have separate terms.

The [client notices](https://yufengnigel.github.io/ShiziDesk/notices.txt) include model, runtime, icon and browser polyfill attributions. The [browser polyfill notices](../web/licenses/vite-modulepreload.txt) also cover the modulepreload code shipped in version 2.3.0. The Chinese book sample quotes *Happy Rain on a Spring Night* (《春夜喜雨》) by Du Fu (唐·杜甫). The app renders the text using local fonts.

For a missing credit or a copyright question, [open a public issue](https://github.com/yufengnigel/ShiziDesk/issues/new) with the version, component or file, a public source link and the requested correction. Keep personal information and private documents out of public issues.

## 中文说明

从 2.3.1 起，拾字 OCR（ShiziDesk）更名为 **映字舟 OCR**，英文名为 **GlyphSkiff OCR**。仓库和网址不变，旧版本保留原名。

| 客户端 | 升级方式 |
| --- | --- |
| 网页 | 保留原书签。先保存识别结果，关闭所有旧页面，联网重新打开。同一浏览器配置下会保留语言选择，首次使用可能重新下载模型。 |
| Chrome 和 Edge | 先保存结果，将新版 ZIP 解压到临时文件夹。备份原扩展目录，用新文件替换原目录内容，保持路径不变。在扩展管理页点击“重新加载”。 |
| Android | 直接安装新版测试 APK。与本仓库发布的 2.3.0 测试版使用相同应用 ID 和签名密钥。使用其他密钥自行签名的版本无法直接覆盖安装。 |
| 桌面 | 按[安装指南](install.md)重新生成启动器，快捷方式指向 `GlyphSkiff.exe`、`GlyphSkiff.app` 或 `GlyphSkiff.desktop`。设置和资料库路径沿用原位置。 |

可以使用中英文名称介绍项目和说明兼容性。分支和改版请明确标注发布者，避免用户误认成官方发行版。此说明不改变自有代码的 [MIT 许可](../LICENSE)。分发时请保留版权和许可声明，并遵守[各第三方组件的条款](../THIRD_PARTY.md)。

[随包许可](https://yufengnigel.github.io/ShiziDesk/notices.txt)收录模型、运行库、图标和浏览器兼容代码的授权与署名。[浏览器兼容代码声明](../web/licenses/vite-modulepreload.txt)也适用于 2.3.0 中的预加载兼容代码。中文书页示例节选自唐代杜甫《春夜喜雨》，由本机字体绘制。

如发现署名遗漏或有版权疑问，请通过 [GitHub 公开议题](https://github.com/yufengnigel/ShiziDesk/issues/new)提供版本、组件或文件名、公开来源链接及更正建议。请勿公开个人信息或私密文件。
