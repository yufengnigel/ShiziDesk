"""Only run on an isolated, disposable Android emulator with the app installed."""

import re
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

APP = "io.github.yufengnigel.shizidesk"


def adb(*args):
    return subprocess.check_output(["adb", *args], text=True, timeout=22).strip()


def shell(*args):
    return adb("shell", *args)


def overview():
    shell("uiautomator", "dump", "/sdcard/ui.xml")
    root = ET.fromstring(adb("exec-out", "cat", "/sdcard/ui.xml"))
    return [
        (n.get("text", "") + " " + n.get("content-desc", ""), n.get("bounds")) for n in root.iter("node")
    ]


def launcher_wait_target(nodes):
    # A cold Pixel emulator can obscure the app with its own launcher ANR.
    titles = {"Pixel Launcher isn't responding", "Pixel Launcher isn’t responding"}
    if not any(value.strip() in titles for value, _ in nodes):
        return None
    return next((bounds for value, bounds in nodes if value.strip() == "Wait"), None)


def tap_bounds(bounds):
    x, y, r, b = map(int, re.findall(r"\d+", bounds))
    shell("input", "tap", str((x + r) // 2), str((y + b) // 2))
    time.sleep(2)


def find(text, timeout=45):
    end = time.monotonic() + timeout
    last = []
    waited_for_launcher = False
    while time.monotonic() < end:
        try:
            last = overview()
            wait = launcher_wait_target(last)
            if wait and not waited_for_launcher:
                print("Waiting once for Pixel Launcher to respond")
                waited_for_launcher = True
                tap_bounds(wait)
                continue
            for value, bounds in last:
                if text.lower() in value.lower():
                    print("Found", text, repr(value[:130]))
                    return bounds
        except (subprocess.CalledProcessError, ET.ParseError, subprocess.TimeoutExpired):
            pass
        time.sleep(1)
    print([(s[:60], b) for s, b in last if s.strip()][-30:])
    raise AssertionError(text)


def tap(label):
    tap_bounds(find(label))


def start():
    shell("am", "force-stop", APP)
    print(shell("am", "start", "-W", "-n", APP + "/.Main")[:260])


if shell("getprop", "ro.kernel.qemu") != "1":
    raise SystemExit("An isolated emulator is required")
shell("settings", "put", "secure", "show_ime_with_hard_keyboard", "0")
print(shell("dumpsys", "webviewupdate").splitlines()[:4])
start()
find("GlyphSkiff")
tap("Meeting note")
find("Design review", 100)
print("Bundled OCR passed")


def check_action(button, package):
    start()
    tap(button)
    activity = shell("dumpsys", "activity", "activities")
    top = [l for l in activity.splitlines() if "topResumedActivity" in l or "mResumedActivity" in l]
    print("Opened", button, top[:2])
    assert any(package in item.lower() for item in top), button


# Use a fresh MediaStore entry. No user files or external accounts are involved.
picture = Image.new("RGB", (780, 150), "white")
ImageDraw.Draw(picture).text(
    (32, 26), "Local sample 2026", font=ImageFont.truetype("DejaVuSans.ttf", 64), fill="black"
)
target = Path("/tmp/shizi-ocr-fixture.png")
picture.save(target)
adb("push", str(target), "/sdcard/Pictures/shizi-ocr-fixture.png")
shell(
    "am",
    "broadcast",
    "-a",
    "android.intent.action.MEDIA_SCANNER_SCAN_FILE",
    "-d",
    "file:///sdcard/Pictures/shizi-ocr-fixture.png",
)
uri = "content://media/external/images/media"
for _ in range(12):
    listing = shell("content", "query", "--uri", uri, "--projection", "_id:_display_name")
    match = re.search(r"_id=(\d+), _display_name=shizi-ocr-fixture.png", listing)
    if match:
        break
    time.sleep(1)
assert match, listing[:200]
shell("am", "force-stop", APP)
print(
    shell(
        "am",
        "start",
        "-W",
        "-n",
        APP + "/.Main",
        "-a",
        "android.intent.action.SEND",
        "-t",
        "image/png",
        "-d",
        uri + "/" + match.group(1),
        "--grant-read-uri-permission",
        "--eu",
        "android.intent.extra.STREAM",
        uri + "/" + match.group(1),
    )
)
find("Local sample 2026", 100)
print("Android share and local OCR passed")

# Finish the document picker before opening the camera. Leaving it on screen
# can resume the system picker at the top of the app's task on a relaunch.
check_action("Gallery", "documentsui")
tap("shizi-ocr-fixture")
find("Local sample 2026", 100)
print("Gallery selection and OCR passed")
check_action("Camera", "camera")
print("System camera dispatch passed")
