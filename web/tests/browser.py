"""Optional browser tests. Run on localhost with Python Playwright and a current Chromium."""

import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BROWSER = os.environ.get("SHIZI_BROWSER", "chromium")


class QuietHTTP(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def smoke(pw, url):
    browser = pw.chromium.launch(channel=BROWSER, headless=True)
    context = browser.new_context(locale="zh-CN", viewport={"width": 1366, "height": 850})
    page = context.new_page()
    errors, outbound = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "request",
        lambda r: (
            outbound.append(r.url)
            if r.method != "GET" or (r.url.startswith("http") and not r.url.startswith(url))
            else None
        ),
    )
    assert page.goto(url).status == 200
    page.wait_for_selector("h1")
    assert page.locator(".language option").count() == 24
    assert page.locator("header option").count() == 8
    assert "映字舟" in page.locator(".brand").inner_text() and "映字舟 OCR" in page.title()
    page.locator("footer button").click()
    notices = page.locator('dialog pre[aria-busy="false"]').inner_text()
    for owner in ("映字舟", "VoidZero Inc. and Vite contributors", "Guy Bedford", "RapidOCR"):
        assert owner in notices
    page.locator("dialog button").click()
    text = page.locator("textarea")
    page.locator("input[type=file]").first.set_input_files(
        {"name": "invalid.png", "mimeType": "image/png", "buffer": b"invalid"}
    )
    page.locator(".alert").wait_for(timeout=6000)
    page.locator(".examples button").first.click()
    assert "产品设计周会" in text.input_value(timeout=55000)
    page.locator(".panel:last-child .row button").first.click()
    assert "\n" not in text.input_value()
    page.locator(".panel:last-child .row button").first.click()
    assert "\n" in text.input_value()
    text.fill("Line 1\n第二行")
    with page.expect_download() as pending:
        page.locator('[aria-label="导出 TXT"]').click()
    assert pending.value.suggested_filename == "GlyphSkiff.txt"
    assert pending.value.path().read_text(encoding="utf-8-sig") == "Line 1\n第二行"
    page.locator(".back").click()
    page.locator(".language select").select_option("en")
    page.locator("header select").select_option("en")
    page.locator(".examples button").first.click()
    assert "GlyphSkiff" in page.locator(".brand").inner_text() and "GlyphSkiff OCR" in page.title()
    assert "Design review" in text.input_value(timeout=55000)
    for w in (320, 390, 768, 1366):
        page.set_viewport_size({"width": w, "height": 850})
        assert page.evaluate("document.body.scrollWidth<=innerWidth")
    context.set_offline(True)
    page.reload()
    page.locator(".examples button").nth(1).click()
    assert "Shopping list" in text.input_value(timeout=55000)
    assert not errors, errors
    assert not outbound, outbound
    print(BROWSER, browser.version, "OCR, correction, export, mobile layout and offline reload passed")
    browser.close()


if __name__ == "__main__":
    with ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(QuietHTTP, directory=str(ROOT / "dist"))
    ) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as runtime:
                smoke(runtime, "http://127.0.0.1:" + str(server.server_port) + "/")
        finally:
            server.shutdown()
