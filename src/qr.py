"""Local QR extraction. Keep data as plain text only; never follow URLs."""

from PIL import Image, ImageOps
from typing import NamedTuple


class Code(NamedTuple):
    text: str
    area: tuple


def _result(text, points, original, working, scale=1, pad=0):
    sx = original[0] / working[0]
    sy = original[1] / working[1]
    x = [round((a - pad) * sx / scale) for a, _ in points]
    y = [round((b - pad) * sy / scale) for _, b in points]
    return Code(
        text, (max(0, min(x)), max(0, min(y)), min(original[0], max(x)), min(original[1], max(y)))
    )


def read(image, *, thorough=False):
    if min(image.size) < 12:
        return []
    gray = image.convert("L")
    gray.thumbnail((3200, 3200) if thorough else (2048, 2048), Image.Resampling.LANCZOS)
    try:
        import zxingcpp as zx
    except (ImportError, OSError):
        zx = None

    def variants():
        yield gray, 1, 0
        if not thorough:
            return
        # Work from original pixels, independent of the interactive canvas zoom.
        k = min(4, max(1, 640 // max(gray.size)))
        for method in (Image.Resampling.NEAREST, Image.Resampling.BICUBIC):
            resized = gray if k == 1 else gray.resize((gray.width * k, gray.height * k), method)
            border = max(16, min(128, max(resized.size) // 6))
            yield ImageOps.expand(resized, border, 255), k, border
            if k == 1:
                break

    if zx:
        for view, k, border in variants():
            try:
                found = zx.read_barcodes(
                    view,
                    formats=zx.BarcodeFormat.QRCode,
                    text_mode=zx.TextMode.Plain,
                    try_rotate=True,
                    try_invert=True,
                    try_downscale=True,
                    return_errors=False,
                )
                values = []
                for item in found:
                    if not item.valid or not item.text.strip():
                        continue
                    loc = item.position
                    points = [
                        (p.x, p.y)
                        for p in (loc.top_left, loc.top_right, loc.bottom_left, loc.bottom_right)
                    ]
                    values.append(_result(item.text, points, image.size, gray.size, k, border))
                if values:
                    return sorted(values, key=lambda val: (val.area[1], val.area[0]))
            except (ValueError, RuntimeError, TypeError, UnicodeError):
                continue
    if not thorough and zx:
        return []
    # Maintain support for an older portable runtime that only includes OpenCV.
    import cv2
    import numpy as np

    cv2.setNumThreads(1)
    detector = cv2.QRCodeDetector()
    for view, k, border in variants():
        try:
            text, points, _ = detector.detectAndDecode(np.asarray(view))
            if text and text.strip() and points is not None:
                return [_result(text, points.reshape(-1, 2), image.size, gray.size, k, border)]
        except (cv2.error, UnicodeError, ValueError):
            continue
    return []


def inside_code(box, codes, ratio):
    # Discard OCR noise inside a QR symbol, preserving any real surrounding labels.
    x, y, r, b = (v / ratio for v in box[:4])
    area = max(1, (r - x) * (b - y))
    for item in codes:
        x0, y0, x1, y1 = item.area
        overlap = max(0, min(r, x1) - max(x, x0)) * max(0, min(b, y1) - max(y, y0))
        if overlap / area >= 0.55:
            return True
    return False


def payloads(codes):
    return list(dict.fromkeys(code.text for code in codes))
