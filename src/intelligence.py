"""Optional CPU models and image composition. Models never leave this machine."""

from languages import L

import os
import threading
import re
import time
import tempfile
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw
import desktop

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"
VISION = MODELS / "vision"
OCR_PROFILES = {"standard": "标准 · PP-OCRv4", "fast": "速读 · 轻量缩放", "enhanced": "精读 · 小字增强"}


def profile_label(profile):
    import ocr_languages

    text = L(OCR_PROFILES[profile])
    if profile == "standard" and ocr_languages.ACTIVE != "zh":
        text = text.split(" · ")[0]
    return text


VISION_TASKS = {
    "文档识别": "OCR:",
    "表格转结构": "Table Recognition:",
    "公式转 LaTeX": "Formula Recognition:",
    "图表解析": "Chart Recognition:",
    "印章识别": "Seal Recognition:",
}
guard = threading.RLock()
_models = {}


def unload():
    import gc

    with guard:
        _models.clear()
        import core

        core._engine = None
    gc.collect()


def session(path):
    import onnxruntime as ort

    cfg = ort.SessionOptions()
    cfg.intra_op_num_threads = 1
    cfg.inter_op_num_threads = 1
    cfg.enable_cpu_mem_arena = False
    cfg.log_severity_level = 3
    return ort.InferenceSession(str(path), cfg, providers=["CPUExecutionProvider"])


def erase(image, mask, method="migan"):
    import numpy as np
    import cv2

    cv2.setNumThreads(1)
    if image.size != mask.size:
        raise ValueError(L("蒙版尺寸不一致"))
    m = mask.convert("L")
    bounds = m.getbbox()
    if not bounds:
        raise ValueError(L("请先涂抹需要擦除的区域"))
    x, y, r, b = bounds
    pad = min(440, max(96, max(r - x, b - y)))
    region = (max(0, x - pad), max(0, y - pad), min(image.width, r + pad), min(image.height, b + pad))
    crop = image.convert("RGB").crop(region)
    sm = m.crop(region)
    ws, hs = crop.size
    crop.thumbnail((1600, 1600))
    if min(crop.size) < 64:
        raise ValueError(L("图片太小，请使用更大的截图"))
    rgb = np.array(crop)
    cut = np.array(sm.resize(crop.size, Image.Resampling.NEAREST))
    if cut.min() > 0:
        raise ValueError(L("请保留一些背景，缩小涂抹范围后再试"))
    if method == "migan":
        if not (MODELS / "migan.onnx").is_file():
            raise ValueError(L("未安装 models/migan.onnx。可切换到快速修复。"))
        with guard:
            if "migan" not in _models:
                _models["migan"] = session(MODELS / "migan.onnx")
            model = _models["migan"]
            inp = {
                model.get_inputs()[0].name: rgb.transpose(2, 0, 1)[None].copy(),
                model.get_inputs()[1].name: (255 - cut)[None, None],
            }
            pred = model.run(None, inp)[0][0].transpose(1, 2, 0)
    else:
        pred = cv2.inpaint(rgb, cut, 4, cv2.INPAINT_TELEA)
    result = image.convert("RGB").copy()
    result.paste(Image.fromarray(pred).resize((ws, hs), Image.Resampling.LANCZOS), region[:2], sm)
    return result


def translate(lines, direction):
    import ctranslate2
    import sentencepiece as sp

    if direction not in ("zh_en", "en_zh"):
        raise ValueError(L("请选择中英翻译方向"))
    path = MODELS / direction
    if not all(p.is_file() for p in translation_files(direction)):
        raise ValueError(L("翻译模型不完整，请按说明安装 models/{0}。", direction))
    with guard:
        if direction not in _models:
            # Python's filesystem support preserves Unicode paths on Windows. Some
            # native wheels still open narrow paths, so load their bytes explicitly.
            vocab = sp.SentencePieceProcessor(model_proto=(path / "sentencepiece.model").read_bytes())
            kwargs = {}
            if not str(path).isascii():
                kwargs["files"] = {
                    n: (path / "model" / n).read_bytes()
                    for n in ("model.bin", "config.json", "shared_vocabulary.json")
                }
            _models[direction] = (
                vocab,
                ctranslate2.Translator(
                    direction if kwargs else str(path / "model"),
                    device="cpu",
                    compute_type="int8",
                    inter_threads=1,
                    intra_threads=1,
                    **kwargs,
                ),
            )
        tok, tr = _models[direction]
        answer = [""] * len(lines)
        chunks = []
        ids = []
        for i, line in enumerate(lines):
            if (
                not re.search("[\u3400-\u9fff]" if direction == "zh_en" else "[a-zA-Z]{2}", line)
                or re.fullmatch(r"[\dA-Z_.+/\- ]+", line)
                and any(k.isdigit() for k in line)
            ):
                answer[i] = line
                continue
            pieces = tok.encode(line, out_type=str)
            for j in range(0, len(pieces), 196):
                chunks.append(pieces[j : j + 196])
                ids.append(i)
        for start in range(0, len(chunks), 16):
            outs = tr.translate_batch(
                chunks[start : start + 16], beam_size=2, max_decoding_length=300, repetition_penalty=1.1
            )
            for k, out in enumerate(outs):
                value = tok.decode(out.hypotheses[0]).replace("▁", " ").strip()
                if direction == "en_zh":
                    value = re.sub(r"(?<=[\u4e00-\u9fa5]) +(?=[\u4e00-\u9fa5])", "", value)
                index = ids[start + k]
                answer[index] = (answer[index] + " " + value).strip()
        return answer


def overlay(im, boxes, translated):
    import numpy as np
    import cv2

    cv2.setNumThreads(1)
    draw_on = im.convert("RGB")
    pixels = np.array(draw_on)
    mask = np.zeros(pixels.shape[:2], np.uint8)
    to_draw = []
    for box, val in zip(boxes, translated):
        if not val or box[4] == val:
            continue
        x, y, r, b = map(int, box[:4])
        x = max(0, x)
        y = max(0, y)
        r = min(im.width, r)
        b = min(im.height, b)
        if r - x < 5 or b - y < 4:
            continue
        area = pixels[y:b, x:r]
        back = np.median(area, axis=(0, 1))
        diff = np.abs(area.astype(np.int16) - back)
        pen = (np.max(diff, axis=2) > 38).astype("uint8") * 255
        mask[y:b, x:r] = cv2.dilate(pen, np.ones((3, 3), np.uint8))
        to_draw.append((x, y, r, b, val, ("#16223b" if np.mean(back) > 128 else "#ffffff")))
    if to_draw:
        arr = cv2.inpaint(pixels, mask, 3, cv2.INPAINT_TELEA)
        draw_on = Image.fromarray(arr)
        for x, y, r, b, s, color in to_draw:
            f = desktop.document_font(min(128, max(10, b - y)))
            left, up, right, down = f.getbbox(s)
            w = max(1, right - left)
            h = max(1, down - up)
            if w * h > 5000000:
                continue
            ink = Image.new("L", (w, h))
            ImageDraw.Draw(ink).text((-left, -up), s, font=f, fill=255)
            ratio = min((r - x) / w, (b - y) * 0.83 / h)
            target = max(1, int(w * ratio)), max(1, int(h * ratio))
            ink = ink.resize(target, Image.Resampling.LANCZOS)
            draw_on.paste(
                color,
                (
                    x,
                    y + (b - y - target[1]) // 2,
                    x + target[0],
                    y + (b - y - target[1]) // 2 + target[1],
                ),
                ink,
            )
    return draw_on


def translate_image(im, boxes, direction):
    if not boxes:
        raise ValueError(L("需要先识别出图片文字"))
    lines = translate([b[4] for b in boxes], direction)
    return overlay(im, boxes, lines), lines


def vision_paths(folder=None):
    directory = Path(folder).resolve() if folder else VISION
    return (
        VISION / ("llama-mtmd-cli.exe" if desktop.WINDOWS else "llama-mtmd-cli"),
        directory / "PaddleOCR-VL-1.5.gguf",
        directory / "PaddleOCR-VL-1.5-mmproj.gguf",
    )


def vision(im, task, folder=None, cancel=None):
    cli, model, proj = vision_paths(folder)
    if not cli.is_file() or not os.access(cli, os.X_OK):
        if not desktop.WINDOWS:
            raise ValueError(L("请安装可执行文件 models/vision/llama-mtmd-cli。"))
        raise ValueError(L("请先在 models/vision 中安装 llama-mtmd-cli.exe 和配套的 DLL。"))
    if not all(p.is_file() for p in (model, proj)):
        raise ValueError(L("缺少视觉模型，请在模型管理中选择 PaddleOCR-VL 的 GGUF 目录。"))
    if task not in VISION_TASKS:
        raise ValueError(L("未知解析类型"))
    with guard, tempfile.TemporaryDirectory(prefix="shizi-vl-") as temp:
        img = im.convert("RGB")
        img.thumbnail((1450, 1450), Image.Resampling.LANCZOS)
        file = Path(temp) / "page.png"
        img.save(file)

        def model_arg(p):
            return p.name if p.parent == cli.parent else str(p)

        cmd = [
            str(cli),
            "-m",
            model_arg(model),
            "--mmproj",
            model_arg(proj),
            "--image",
            str(file),
            "-p",
            VISION_TASKS[task],
            "--jinja",
            "-t",
            "1",
            "-tb",
            "1",
            "-ngl",
            "0",
            "--temp",
            "0",
            "-n",
            "1536",
            "-c",
            "3072",
            "-b",
            "128",
            "-ub",
            "128",
            "--no-repack",
            "--image-max-tokens",
            "960",
            "--no-warmup",
        ]
        with subprocess.Popen(
            cmd,
            cwd=str(cli.parent),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=desktop.NO_WINDOW,
            env={**os.environ, "CUDA_VISIBLE_DEVICES": "-1"},
        ) as proc:
            t = time.monotonic()
            while True:
                try:
                    raw, log = proc.communicate(timeout=0.5)
                    break
                except subprocess.TimeoutExpired:
                    if time.monotonic() - t > 210 or (cancel and cancel.is_set()):
                        proc.kill()
                        proc.communicate()
                        raise ValueError(L("视觉模型处理已停止或超时，可缩小选区重试。"))
        if proc.returncode:
            raise RuntimeError(L("视觉模型加载失败，请核对模型文件和可用内存。"))
        result = raw.decode("utf8", "replace").replace("<|im_end|>", "").replace("\r", "").strip()
        if not result:
            raise RuntimeError(L("没有得到解析结果，请改用更清晰的局部图片。"))
        return result


def ocr_files():
    from importlib.util import find_spec

    base = Path(find_spec("rapidocr_onnxruntime").origin).parent / "models"
    return [
        base / name
        for name in (
            "ch_PP-OCRv4_det_infer.onnx",
            "ch_PP-OCRv4_rec_infer.onnx",
            "ch_ppocr_mobile_v2.0_cls_infer.onnx",
        )
    ]


def translation_files(direction):
    base = MODELS / direction
    return [base / "sentencepiece.model"] + [
        base / "model" / name for name in ("model.bin", "config.json", "shared_vocabulary.json")
    ]


def model_info(folder=None):
    def entry(title, files, usage):
        exists = all(p.is_file() and p.stat().st_size > 128 for p in files)
        size = sum(p.stat().st_size for p in files if p.is_file())
        return title, usage, exists, round(size / 1048576, 1)

    yield entry("PP-OCRv4", ocr_files(), L("中英文字与表格"))
    yield entry("MI-GAN", [MODELS / "migan.onnx"], L("蒙版修复与智能擦除"))
    for k, title in [("en_zh", L("英译中")), ("zh_en", L("中译英"))]:
        yield entry("OPUS-MT · " + title, translation_files(k), L("本地文字与图片翻译"))
    yield entry("PaddleOCR-VL 1.5", vision_paths(folder), L("表格、公式、图表、印章"))
