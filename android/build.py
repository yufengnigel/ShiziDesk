"""Build and verify the Android test APK with JDK 17 and the Android 35 SDK."""

import os
import secrets
import subprocess
import tempfile
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WEB = ROOT / "web/dist"
SDK = Path(os.environ["ANDROID_HOME"])
TOOLS = SDK / "build-tools/35.0.0"
PLATFORM = SDK / "platforms/android-35/android.jar"
JAVA = Path(os.environ["JAVA_HOME"]) / "bin"
WIN = os.name == "nt"
MANIFEST = HERE / "AndroidManifest.xml"
VERSION = (
    ElementTree.parse(MANIFEST).getroot().get("{http://schemas.android.com/apk/res/android}versionName")
)
OUT = ROOT / "release" / f"GlyphSkiff-{VERSION}-Android-test.apk"
# Keep the project-specific signing key outside the checkout, including for local test builds.
KEYS = Path.home() / ".android" / "shizidesk-testing"


def run(*argv, env=None):
    subprocess.run(
        [str(a) for a in argv],
        check=True,
        env=env,
        creationflags=subprocess.CREATE_NO_WINDOW if WIN else 0,
    )


def tool(name):
    return TOOLS / (name + (".exe" if WIN else ""))


def main():
    assert (WEB / "index.html").is_file(), "Build web/ first"
    assert len(list((WEB / "engine").glob("*.onnx"))) == 8
    assert PLATFORM.exists() and tool("aapt2").exists(), (
        "Install Android platform 35 and Build Tools 35.0.0"
    )
    OUT.parent.mkdir(exist_ok=True)
    KEYS.mkdir(parents=True, exist_ok=True, mode=0o700)
    store = KEYS / "test.p12"
    config = KEYS / "password"
    if not store.exists() and not config.exists():
        with config.open("x", encoding="ascii") as stream:
            stream.write(secrets.token_hex(24))
        config.chmod(0o600)
    env = {**os.environ, "SHIZI_TEST_PASS": config.read_text(encoding="ascii").strip()}
    if not store.exists():
        run(
            JAVA / "keytool",
            "-genkeypair",
            "-alias",
            "shizidesk-test",
            "-keyalg",
            "RSA",
            "-keysize",
            "3072",
            "-validity",
            "10000",
            "-keystore",
            store,
            "-storetype",
            "PKCS12",
            "-storepass:env",
            "SHIZI_TEST_PASS",
            "-dname",
            "CN=ShiziDesk Test",
            "-noprompt",
            env=env,
        )
    with tempfile.TemporaryDirectory(prefix="shizi-") as tmp:
        tmp = Path(tmp)
        dex, classes, gen = tmp / "dex", tmp / "classes", tmp / "gen"
        for d in (dex, classes, gen, tmp / "drawable-nodpi"):
            d.mkdir()
        icon = tmp / "drawable-nodpi/icon.png"
        icon.write_bytes((ROOT / "docs/icon.png").read_bytes())
        run(tool("aapt2"), "compile", "--dir", HERE / "res", "-o", tmp / "res.zip")
        run(tool("aapt2"), "compile", icon, "-o", tmp)
        base = tmp / "base.apk"
        run(
            tool("aapt2"),
            "link",
            "-o",
            base,
            "-I",
            PLATFORM,
            "--manifest",
            MANIFEST,
            "--java",
            gen,
            tmp / "res.zip",
            *tmp.glob("*.flat"),
        )
        run(
            JAVA / "javac",
            "-source",
            "8",
            "-target",
            "8",
            "-encoding",
            "UTF-8",
            "-bootclasspath",
            str(PLATFORM) + os.pathsep + str(TOOLS / "core-lambda-stubs.jar"),
            "-d",
            classes,
            *gen.rglob("*.java"),
            *(HERE / "src").glob("*.java"),
        )
        run(
            JAVA / "java",
            "-cp",
            TOOLS / "lib/d8.jar",
            "com.android.tools.r8.D8",
            "--release",
            "--min-api",
            "28",
            "--lib",
            PLATFORM,
            "--output",
            dex,
            *classes.rglob("*.class"),
        )
        with ZipFile(base, "a", compression=ZIP_DEFLATED) as apk:
            apk.write(dex / "classes.dex", "classes.dex")
            for f in sorted(WEB.rglob("*")):
                rel = f.relative_to(WEB)
                if not f.is_file() or f.is_symlink():
                    continue
                if (len(rel.parts) == 2 and rel.parts[0] in {"engine", "assets"}) or rel.as_posix() in {
                    "index.html",
                    "icon.png",
                    "scan.svg",
                    "notices.txt",
                }:
                    apk.write(f, "assets/" + f.relative_to(WEB).as_posix())
        run(tool("zipalign"), "-f", "4", base, tmp / "aligned.apk")
        apksigner = [JAVA / "java", "-jar", TOOLS / "lib/apksigner.jar"]
        run(
            *apksigner,
            "sign",
            "--ks",
            store,
            "--ks-pass",
            "env:SHIZI_TEST_PASS",
            "--v4-signing-enabled",
            "false",
            "--out",
            OUT,
            tmp / "aligned.apk",
            env=env,
        )
        run(*apksigner, "verify", "--verbose", "--print-certs", OUT)
        run(tool("zipalign"), "-c", "4", OUT)
        run(tool("aapt"), "dump", "permissions", OUT)
    print(OUT.name, OUT.stat().st_size)


if __name__ == "__main__":
    main()
