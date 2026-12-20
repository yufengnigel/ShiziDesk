"""Prepare verified model assets from the desktop installation. No network access."""

import json
import sys
from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path

import onnxruntime as ort

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
import ocr_languages as languages

assets = HERE / "build" / "assets"
assets.mkdir(parents=True, exist_ok=True)
checks = json.loads((ROOT / "src/model-checks.json").read_text(encoding="utf8"))
base = Path(find_spec("rapidocr_onnxruntime").origin).parent / "models"
packs = {}


def prepare(key, source, digest):
    data = source.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise RuntimeError(f"Unexpected model checksum: {source.name}")
    filename = f"{key}-{digest[:12]}.onnx"
    (assets / filename).write_bytes(data)
    entry = {"file": filename, "sha256": digest, "bytes": len(data)}
    if key != "det":
        session = ort.InferenceSession(data, providers=["CPUExecutionProvider"])
        chars = session.get_modelmeta().custom_metadata_map["character"].splitlines()
        alphabet = ["", *chars, " "]
        if len(alphabet) != session.get_outputs()[0].shape[-1]:
            raise ValueError("Unexpected CTC alphabet: " + key)
        entry["alphabet"] = f"{key}-{digest[:12]}.json"
        (assets / entry["alphabet"]).write_text(
            json.dumps(alphabet, ensure_ascii=False), encoding="utf8"
        )
    packs[key] = entry


for key, name in [("det", "ch_PP-OCRv4_det_infer.onnx"), ("zh", "ch_PP-OCRv4_rec_infer.onnx")]:
    prepare(key, base / name, checks[name])
for key, meta in languages.PACKS.items():
    prepare(key, languages.ROOT / meta["file"], meta["sha256"])
catalog = {
    code: {"label": label, "model": languages.PACK_FOR.get(code, "latin") or "zh"}
    for code, label in languages.LANGUAGES.items()
}
(assets / "catalog.json").write_text(
    json.dumps({"languages": catalog, "packs": packs}, ensure_ascii=False, indent=2), encoding="utf8"
)
print(f"Ready: {len(packs)} models for {len(catalog)} languages")
