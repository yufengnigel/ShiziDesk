"""Archive the loaded MV3 directory with the manifest at the ZIP root."""

import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
DIR = HERE / "build/extension"
manifest = json.loads((DIR / "manifest.json").read_text(encoding="utf8"))
assert manifest["manifest_version"] == 3
assert set(manifest["permissions"]) == {"activeTab", "scripting", "contextMenus"}
assert not any(
    k in manifest for k in ("host_permissions", "content_scripts", "optional_host_permissions")
)
assert len(list((DIR / "engine").glob("*.onnx"))) == 8
assert (DIR / "index.html").is_file() and (DIR / "notices.txt").is_file()
out = HERE.parent / "release" / ("GlyphSkiff-" + manifest["version"] + "-Chrome-Edge.zip")
out.parent.mkdir(exist_ok=True)
with ZipFile(out, "w", compression=ZIP_DEFLATED) as z:
    for path in sorted(DIR.rglob("*")):
        if path.is_file():
            assert path.suffix in {
                ".js",
                ".mjs",
                ".json",
                ".html",
                ".css",
                ".onnx",
                ".wasm",
                ".txt",
                ".png",
                ".svg",
            }
            assert DIR.resolve() in path.resolve().parents
            z.write(path, path.relative_to(DIR).as_posix())
with ZipFile(out) as z:
    assert z.testzip() is None and "manifest.json" in z.namelist()
print(out.name, out.stat().st_size)
