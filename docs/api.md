# CLI and local API · 命令行与本机 API

[Installation](install.md) · [Language codes](languages.md#ocr-language-codes) · [中文](#单文件命令行)

## Command line

From the project root, pass an input image or PDF followed by a new output path. PDF pages start at 1. A `.txt` output contains text only. Other extensions receive JSON with text, bounding boxes, tables and QR results.

```sh
.venv/bin/python src/core.py --page 2 --profile standard report.pdf page-2.json
.venv/bin/python tools/fetch_ocr.py ja
.venv/bin/python src/core.py --lang ja page.png japanese.json
```

On Windows see the PowerShell commands below. The CLI defaults to `zh` (Chinese and English). Neither CLI nor API downloads a missing model during recognition.

## Local service

Start **Local API** in the sidebar. Use the port shown there on `127.0.0.1` and include `Authorization: Bearer <token>` in every request. The token changes when the service restarts. Browser requests with an `Origin` header are rejected.

| Endpoint | Input and result |
| --- | --- |
| `GET /v1/health` | Returns the version, engine, selected language, installed language codes and call count. |
| `POST /v1/ocr` | Send `image` as Base64. Optional `language` overrides the selected language for this request. Optional `fields` lists field names separated by commas. |
| `POST /v1/extract` | Send `text` and comma-separated `fields` to extract named values. |

Send UTF-8 JSON with a total body size of at most 16,000,000 bytes, including Base64 and JSON overhead. Images must be PNG, JPEG, WebP or BMP, up to 16 megapixels. Use the [Python example](#使用-python-提取字段) below to enter the port and token at runtime.

## 单文件命令行

在项目根目录运行。图片和 PDF 均可作为输入，PDF 页码从 1 开始。

```powershell
.\.venv\Scripts\python.exe src\core.py --page 2 --profile standard report.pdf page-2.json
.\.venv\Scripts\python.exe src\core.py image.png result.txt
.\.venv\Scripts\python.exe src\core.py --lang ja page.png japanese.json
```

输出文件应使用新名称。`.txt` 只保存文字，其他扩展名输出 UTF-8 JSON，包含文字、识别框、表格和二维码结果。可选模式为 `standard`、`fast` 和 `enhanced`。

`--lang` 接受[识别语言代码](languages.md#ocr-language-codes)。命令行默认 `zh`（中文和英文），独立于桌面应用的选择。请先安装所需模型，例如 `.\.venv\Scripts\python.exe tools\fetch_ocr.py ja ko es`。命令行和 API 均不会自动下载。

## 本机 API

在应用左侧打开 **本机 API** 并启动服务。使用面板显示的端口和本次令牌。服务只监听 `127.0.0.1`，每个请求都需要 `Authorization: Bearer <令牌>`，拒绝带 `Origin` 的浏览器请求。使用完毕请关闭服务。

| 方法 | 路径 | 参数 |
| --- | --- | --- |
| GET | `/v1/health` | 无请求体，返回版本、识别引擎、调用计数、当前识别语言 `language` 与已安装语言代码列表 `installed` |
| POST | `/v1/extract` | `text` 为待处理文本，`fields` 为逗号分隔的字段名称 |
| POST | `/v1/ocr` | `image` 为图片字节的标准 Base64，`fields` 和 `language` 可选 |

`POST /v1/ocr` 默认使用桌面端当前选择。指定 `"language": "ko"` 可仅在本次请求中读取韩语，返回的 `language` 表示本次使用的语言。无效代码或未安装模型返回 `400`。

POST 使用 UTF-8 JSON，请求体包含编码和 JSON 封装后最多 16,000,000 字节。支持 PNG、JPEG、WebP 和 BMP，图片不超过 1,600 万像素。接口只接受数据本身，不读取请求中指定的磁盘路径或网址。

### 使用 Python 提取字段

启动服务后运行以下示例。端口和令牌在运行时输入。

```python
from getpass import getpass
from http.client import HTTPConnection
import json

port = int(input("端口 > "))
token = getpass("本次令牌 > ")
payload = {"text": "报价编号：SZ-2026-031\n合计：910.00 元", "fields": "报价编号,合计"}
headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
client = HTTPConnection("127.0.0.1", port, timeout=15)
try:
    client.request("POST", "/v1/extract", json.dumps(payload).encode(), headers)
    response = client.getresponse()
    print(response.status, json.loads(response.read()))
finally:
    client.close()
```

`401` 表示本次身份校验失败，`400` 表示请求内容无效，`413` 表示请求体大小不符合接口限制。若服务重启，请重新从面板获取令牌。
