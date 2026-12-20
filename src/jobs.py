from languages import L
import core
import ocr_languages
import json
import threading
import batch
from pathlib import Path
from dataclasses import dataclass, field
from PySide6.QtCore import QThread, Signal
from ui import pil, qimage


@dataclass(eq=False)
class Item:
    label: str
    path: str = ""
    page: int = 0
    image: object = None
    status: str = "等待识别"
    result: dict = field(default_factory=dict)
    error: str = ""

    def original(self):
        if self.image is not None:
            return self.image
        return qimage(core.load_image(self.path, self.page))


class Cancelled(Exception):
    pass


class Queue(QThread):
    ready = Signal(object)
    change = Signal(object, str)
    completed = Signal(object, object)
    alert = Signal(str)

    def __init__(self, entries):
        super().__init__()
        self.entries = entries
        self.stop = threading.Event()
        self.resume = threading.Event()
        self.resume.set()
        self.workflow = None
        self.profile = core.PROFILE
        self.language = ocr_languages.ACTIVE

    def publish(self, item, result):
        if self.workflow and result.get("text") and not result.get("qr_only"):
            try:
                result["ai"] = self.workflow(result["text"], result.get("table", []))
            except Exception as e:
                result["flow_error"] = str(e)[:120]
        self.completed.emit(item, result)

    def checkpoint(self):
        if self.stop.is_set():
            raise Cancelled()
        self.resume.wait()
        if self.stop.is_set():
            raise Cancelled()

    def cancel(self):
        self.stop.set()
        self.resume.set()

    def run(self):
        entries = []
        try:
            for x in self.entries:
                self.checkpoint()
                if isinstance(x, Item):
                    entries.append(x)
                    continue
                try:
                    count = core.pages(x)
                    if count > 1000:
                        raise ValueError(L("单份文档最多处理 1000 页，请拆分后导入"))
                    for i in range(count):
                        it = Item(Path(x).name + (f" · {i + 1}/{count}" if count > 1 else ""), str(x), i)
                        entries.append(it)
                except Exception as ex:
                    it = Item(
                        Path(x).name,
                        str(x),
                        status="无法读取",
                        error=L("文件可能已损坏、受密码保护或页数超限。") + str(ex)[:90],
                    )
                    entries.append(it)
            self.ready.emit(entries)
            pool = [x for x in entries if not x.error]
            if len(pool) > 1:
                self.batch(pool)
            elif pool:
                item = pool[0]
                self.checkpoint()
                self.change.emit(item, "正在识别")
                try:
                    im = (
                        pil(item.image)
                        if item.image is not None
                        else core.load_image(item.path, item.page)
                    )
                    result = core.recognize(im, self.profile, self.language)
                    self.checkpoint()
                    self.publish(item, result)
                except Cancelled:
                    raise
                except Exception as ex:
                    self.completed.emit(item, {"error": str(ex)[:190]})
        except Cancelled:
            self.alert.emit(L("已停止，已完成的结果保留在本次会话。"))
        except Exception as ex:
            self.alert.emit(L("识别未完成 · ") + str(ex)[:200])

    def batch(self, items):
        for item in items:
            self.checkpoint()
            self.change.emit(item, "等待批量队列")
            try:
                with batch.reserve(self.checkpoint, self.stop):
                    self.checkpoint()
                    self.change.emit(item, "正在识别")
                    if item.image is not None:
                        result = core.recognize(pil(item.image), self.profile, self.language)
                    else:
                        result = batch.recognize_page(
                            item.path, item.page, self.profile, self.stop, self.language
                        )
                self.checkpoint()
                self.publish(item, result)
            except Cancelled:
                raise
            except Exception as ex:
                self.checkpoint()
                self.completed.emit(item, {"error": str(ex)[:190]})


class TextAssist(QThread):
    output = Signal(object, str, bool)

    def __init__(self, item, url, key, model, prompt, body):
        super().__init__()
        self.params = (item, url, key, model, prompt, body)

    def run(self):
        import urllib.request as web
        import urllib.parse as urlparse
        import urllib.error

        item, url, key, model, prompt, body = self.params
        try:
            target = urlparse.urlparse(url)
            if target.scheme != "https" and not (
                target.scheme == "http" and target.hostname in ("127.0.0.1", "localhost", "::1")
            ):
                raise ValueError(L("仅支持 HTTPS 或本机服务"))
            if (
                target.username
                or target.password
                or target.query
                or target.fragment
                or not target.hostname
            ):
                raise ValueError(L("请输入完整的服务地址，请勿在地址里填写密钥。"))
            if not url.rstrip("/").endswith("/chat/completions"):
                url = url.rstrip("/") + "/chat/completions"
            payload = json.dumps(
                {
                    "model": model,
                    "messages": [
                        {"role": "system", "content": prompt},
                        {"role": "user", "content": body},
                    ],
                    "stream": False,
                },
                ensure_ascii=False,
            ).encode()
            if len(payload) > 2_000_000:
                raise ValueError(L("文本过长，请分段处理。"))

            class NoRedirect(web.HTTPRedirectHandler):
                def redirect_request(self, *a, **k):
                    return None

            headers = {"Content-Type": "application/json"}
            if key:
                headers["Authorization"] = "Bearer " + key
            req = web.Request(url, payload, headers)
            with web.build_opener(NoRedirect()).open(req, timeout=30) as res:
                v = json.loads(res.read(4_000_000))["choices"][0]["message"]["content"]
                if not isinstance(v, str) or not v.strip():
                    raise ValueError(L("服务未返回文本"))
                self.output.emit(item, v, True)
        except urllib.error.HTTPError as ex:
            self.output.emit(
                item, L("请求失败，状态码 {0}，请检查服务地址、密钥或模型。", ex.code), False
            )
        except (ValueError, KeyError):
            self.output.emit(item, L("无法处理请求，请检查地址和接口响应格式。"), False)
        except Exception:
            self.output.emit(item, L("连接失败，请检查网络与接口配置。"), False)
