"""Offline extraction, user workflows, sandboxed text plugins and loopback-only HTTP."""

from languages import L

import os
import re
import json
import html
import threading
import io
import secrets
import hmac
import base64
import http.server as web
from pathlib import Path
from PIL import Image
import core
import ocr_languages
from intelligence import translate

SCENES = {
    "报价单": "报价编号，日期，交货期，合计",
    "产品参数": "产品名称，型号，规格，材质，功率，电压，价格",
    "个人简历": "姓名，手机号，邮箱，学历，毕业院校，工作年限，意向岗位，期望薪资",
    "联系人": "姓名，公司名称，电话，邮箱，网址，地址",
    "营业执照": "统一社会信用代码，名称，类型，法定代表人，注册资本，成立日期，住所",
    "发票": "发票号码，开票日期，购买方，销售方，不含税金额，税额，价税合计",
    "身份证": "姓名，性别，民族，出生，住址，公民身份号码",
    "银行卡": "银行，卡号，有效期",
    "驾驶证": "姓名，证号，准驾车型，初次领证日期，有效期限",
    "行驶证": "号牌号码，所有人，车辆类型，品牌型号，车辆识别代号，注册日期",
}
ALIASES = {
    "姓名": ["联系人", "联络人", "求职者"],
    "电话": ["手机", "手机号码", "联系方式", "联系电话", "座机"],
    "手机号": ["手机", "手机号码", "联系电话", "电话", "联系方式"],
    "邮箱": ["邮件", "电子邮件", "电子邮箱", "E-mail", "Email"],
    "公司名称": ["企业名称", "单位名称", "客户名称"],
    "型号": ["产品型号", "规格型号"],
    "产品名称": ["产品名", "商品名称", "品名"],
    "毕业院校": ["毕业学校", "就读院校"],
    "意向岗位": ["岗位", "应聘职位", "求职意向", "意向职位"],
    "住址": ["地址", "居住地"],
    "合计": ["总计", "金额合计", "总金额"],
    "报价编号": ["报价单号", "单号"],
    "公民身份号码": ["身份证号", "证件号码"],
    "工作年限": ["工作经验", "工作年数"],
    "学历": ["最高学历"],
    "价格": ["含税价", "单价"],
    "统一社会信用代码": ["信用代码"],
}
PATTERNS = {
    "手机号": r"(?<!\d)1[3-9]\d{9}(?!\d)",
    "邮箱": r"[\w.+-]+@[A-Za-z0-9.-]+\.[a-zA-Z]{2,}",
    "电话": r"(?<!\d)(?:1[3-9]\d{9}|0\d{2,3}[- ]?\d{7,8})(?!\d)",
    "网址": r"(?:https?://|www\.)[a-zA-Z0-9./_?=%\-&]+",
    "统一社会信用代码": r"(?<![0-9A-Z])[0-9A-Z]{18}(?![0-9A-Z])",
    "公民身份号码": r"(?<!\d)\d{17}[\dXx](?!\d)",
    "工作年限": r"\d{1,2}年(?:以上)?",
    "学历": r"博士|研究生|硕士|本科|大专|中专|高中",
    "卡号": r"(?<!\d)(?:\d[ -]?){15,18}\d(?!\d)",
}


def names_from(value):
    if not isinstance(value, str) or len(value) > 1400:
        raise ValueError(L("字段名称过长"))
    return list(dict.fromkeys(f.strip() for f in re.split("[，,、；;]", value) if f.strip()))[:48]


def extract(text, names):
    known = set(names)
    for n in names:
        known.update(ALIASES.get(n, []))
    terms = "|".join(map(re.escape, sorted(known, key=len, reverse=True)))
    out = {}
    for n in names:
        val = ""
        for label in [n] + ALIASES.get(n, []):
            rx = r"(?<![\w])" + re.escape(label) + r"(?:[ \t]*[：:=][ \t]*|[ \t]+)([^\n\t]+)"
            hit = re.search(rx, text, re.I)
            if hit:
                val = re.split(
                    r" {2,}|[；;]|(?:\s+|[,，])(?=(?:" + terms + r")\s*[:：=])", hit[1], flags=re.I
                )[0].strip()
                if val:
                    break
        if not val and n in PATTERNS:
            m = re.search(PATTERNS[n], text, re.I)
            if m:
                val = m[0]
        out[n] = val
    return out


def table_html(grid):
    def row(r, tag):
        return "<tr>" + "".join("<" + tag + ">" + html.escape(v) + "</" + tag + ">" for v in r) + "</tr>"

    if not grid:
        return ""
    return (
        "<table>\n<thead>"
        + row(grid[0], "th")
        + "</thead>\n<tbody>\n"
        + "\n".join(row(r, "td") for r in grid[1:])
        + "\n</tbody>\n</table>"
    )


def run_js(script, text, grid):
    import quickjs

    if len(script.encode()) > 100000:
        raise ValueError(L("插件脚本超过 100 KB"))
    ctx = quickjs.Context()
    ctx.set_memory_limit(16 * 1024 * 1024)
    ctx.set_max_stack_size(256 * 1024)
    ctx.set_time_limit(0.35)
    ctx.eval('"use strict";\n' + script)
    ctx.set("__text", text)
    ctx.set("__table", ctx.parse_json(json.dumps(grid, ensure_ascii=False)))
    output = ctx.eval("String(transform(__text, __table))")
    if not isinstance(output, str) or len(output) > 500000:
        raise ValueError(L("插件输出过大"))
    return output


BUILTINS = {
    "清理多余空白": lambda t, g: "\n".join(" ".join(s.split()) for s in t.splitlines() if s.strip()),
    "连接中文断行": lambda t, g: re.sub(r"(?<=[\u3400-\u9fff])\s*\n\s*(?=[\u3400-\u9fff])", "", t),
    "按行去重": lambda t, g: "\n".join(dict.fromkeys(t.splitlines())),
    "仅提取链接": lambda t, g: "\n".join(dict.fromkeys(re.findall(PATTERNS["网址"], t))),
    "转为网页表格": lambda t, g: table_html(g),
    "表格转 Markdown": lambda t, g: "\n".join(
        "| " + " | ".join(x.replace("|", r"\|") for x in r) + " |"
        for r in ([g[0], ["---"] * len(g[0])] + g[1:] if g else [])
    ),
    "本地英译中": lambda t, g: "\n".join(translate(t.splitlines(), "en_zh")),
    "本地中译英": lambda t, g: "\n".join(translate(t.splitlines(), "zh_en")),
}
for scene, keys in SCENES.items():
    BUILTINS["提取 · " + scene] = lambda t, g, fields=keys: json.dumps(
        extract(t, names_from(L(fields))), ensure_ascii=False, indent=2
    )
DEFAULT_JS = 'function transform(text, table) {\n  return text.split("\\n").map((line, i) => (i+1)+". "+line).join("\\n");\n}'


class Library:
    def __init__(self, test=False):
        self.test = test
        self.folder = Path(os.environ["LOCALAPPDATA"]) / "ShiziDeskOSS"
        self.path = self.folder / "library.json"
        self.data = {
            "plugins": {"添加行号": DEFAULT_JS},
            "flows": {
                "清理并编号": ["清理多余空白", "按行去重", "插件 · 添加行号"],
                "产品表格转网页": ["转为网页表格"],
                "汇总联系人": ["清理多余空白", "提取 · 联系人"],
            },
            "scenes": {},
            "auto": "",
        }
        if not test and self.path.is_file():
            try:
                saved = json.loads(self.path.read_text(encoding="utf8"))
                if all(isinstance(saved[k], type(self.data[k])) for k in self.data):
                    self.data = saved
            except Exception:
                pass

    def save(self):
        if self.test:
            return
        self.folder.mkdir(exist_ok=True, parents=True)
        part = self.path.with_suffix(".tmp")
        part.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf8")
        part.replace(self.path)

    def plugin(self, name, code):
        if not name.strip() or len(name) > 36:
            raise ValueError(L("请填写 1 至 36 字的名称"))
        run_js(code, "第一行\n第二行", [["名称", "型号"], ["轴承", "6204"]])
        self.data["plugins"][name] = code
        self.save()

    def operations(self):
        return (
            list(BUILTINS)
            + ["插件 · " + n for n in self.data["plugins"]]
            + ["模板 · " + n for n in self.data["scenes"]]
        )

    def apply(self, ops, text, table):
        if not ops or len(ops) > 16:
            raise ValueError(L("请选择 1 至 16 个步骤"))
        for op in ops:
            if op in BUILTINS:
                text = BUILTINS[op](text, table)
            elif op.startswith("插件 · ") and op[5:] in self.data["plugins"]:
                text = run_js(self.data["plugins"][op[5:]], text, table)
            elif op.startswith("模板 · ") and op[5:] in self.data["scenes"]:
                text = json.dumps(
                    extract(text, names_from(self.data["scenes"][op[5:]])), ensure_ascii=False, indent=2
                )
            else:
                raise ValueError(L("找不到对应步骤，请检查插件或模板"))
            if len(text) > 500000:
                raise ValueError(L("流程结果过长"))
        return text


class LocalAPI:
    def __init__(self, port=0):
        self.secret = secrets.token_urlsafe(30)
        self.calls = 0
        outer = self

        class Request(web.BaseHTTPRequestHandler):
            def setup(self):
                super().setup()
                self.connection.settimeout(12)

            def log_message(self, *args):
                pass

            def answer(self, status, payload):
                data = json.dumps(payload, ensure_ascii=False).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def allowed(self):
                return (
                    not self.headers.get("Origin")
                    and self.headers.get("Host")
                    in (
                        "127.0.0.1:" + str(self.server.server_port),
                        "localhost:" + str(self.server.server_port),
                    )
                    and hmac.compare_digest(
                        self.headers.get("Authorization", "").encode(),
                        ("Bearer " + outer.secret).encode(),
                    )
                )

            def do_GET(self):
                if not self.allowed():
                    return self.answer(401, {"error": "Unauthorized"})
                if self.path == "/v1/health":
                    return self.answer(
                        200,
                        {
                            "version": "2.1.0",
                            "engine": (ocr_languages.pack(ocr_languages.ACTIVE) or {}).get(
                                "file", "PP-OCRv4"
                            ),
                            "language": ocr_languages.ACTIVE,
                            "installed": [k for k in ocr_languages.LANGUAGES if ocr_languages.ready(k)],
                            "calls": outer.calls,
                        },
                    )
                self.answer(404, {"error": "Unknown path"})

            def do_POST(self):
                if not self.allowed():
                    return self.answer(401, {"error": "Unauthorized"})
                if self.path not in ("/v1/ocr", "/v1/extract"):
                    return self.answer(404, {"error": "Unknown path"})
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if not 0 < length <= 16000000:
                        return self.answer(413, {"error": "Maximum 16000000 bytes"})
                    data = json.loads(self.rfile.read(length))
                    if self.path == "/v1/ocr":
                        request_language = data.get("language", ocr_languages.ACTIVE)
                        if not ocr_languages.ready(request_language):
                            return self.answer(400, {"error": "Install this OCR model first"})
                        raw = base64.b64decode(data["image"], validate=True)
                        with Image.open(io.BytesIO(raw)) as f:
                            if f.width * f.height > 16000000 or f.format not in [
                                "PNG",
                                "JPEG",
                                "WEBP",
                                "BMP",
                            ]:
                                raise ValueError()
                            im = f.convert("RGB")
                        res = core.recognize(im, language=request_language)
                    else:
                        text = data["text"]
                        if not isinstance(text, str) or len(text) > 100000:
                            raise ValueError()
                        res = {"text": text}
                    if "fields" in data:
                        res["fields"] = extract(res["text"], names_from(data["fields"]))
                    outer.calls += 1
                    self.answer(200, res)
                except Exception:
                    self.answer(400, {"error": "Invalid image, text or fields"})

        self.server = web.HTTPServer(("127.0.0.1", port), Request)
        self.port = self.server.server_port
        self.worker = threading.Thread(target=self.server.serve_forever, args=(0.1,), daemon=True)
        self.worker.start()

    def close(self):
        # Avoid waiting on the UI thread for a client which is still sending input.
        self.secret = secrets.token_urlsafe(32)

        def stop():
            self.server.shutdown()
            self.server.server_close()

        t = threading.Thread(target=stop, daemon=True)
        t.start()
        return t
