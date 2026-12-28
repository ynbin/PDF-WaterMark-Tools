#!/usr/bin/env python3
"""v1.6.0 Playwright smoke test for the offline watermark tool."""
from pathlib import Path
import json
import struct
import sys
import tempfile
import zlib

from playwright.sync_api import sync_playwright

PROJECT = Path("/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版")
HTML = PROJECT / "图片型PDF水印工具_离线版.html"
CHROMIUM = "/usr/local/bin/chromium"


def make_png(path: Path) -> None:
    width, height = 120, 80
    raw = b"".join(b"\x00" + b"\xff\xff\xff" * width for _ in range(height))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        )

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )
    path.write_bytes(png)


def main() -> int:
    errors = []
    with tempfile.TemporaryDirectory() as td:
        png = Path(td) / "smoke.png"
        make_png(png)
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=CHROMIUM,
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
            page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)

            page.goto(HTML.as_uri(), wait_until="load", timeout=60000)
            page.wait_for_selector("#wmPreset", timeout=10000)
            page.wait_for_function("() => !!window.AppI18nRefresh", timeout=10000)

            assert page.text_content("#appVersion") == "v1.6.0"
            assert page.locator("#wmPreset option").count() == 5
            assert page.input_value("#wmPreset") == "internal"

            page.select_option("#wmPreset", "confidential")
            page.wait_for_function("() => document.querySelector('#wmText').value === '机密文件'")
            assert page.input_value("#wmFontSize") == "4.5"
            assert page.input_value("#wmSpacing") == "28"
            assert page.input_value("#wmOpacity") == "0.22"
            assert page.input_value("#wmAngle") == "45"
            assert page.input_value("#wmColor").upper() == "#A8322B"

            page.fill("#wmText", "冒烟自定义")
            page.wait_for_function("() => document.querySelector('#wmPreset').value === 'custom'")

            page.reload(wait_until="load", timeout=60000)
            page.wait_for_selector("#wmPreset", timeout=10000)
            page.wait_for_function("() => document.querySelector('#wmText').value === '冒烟自定义'")
            assert page.input_value("#wmPreset") == "custom"

            page.click("#wmResetBtn")
            page.wait_for_function("() => document.querySelector('#wmText').value === '仅供内部使用'")
            assert page.input_value("#wmPreset") == "internal"
            assert page.input_value("#wmColor").upper() == "#808080"

            page.select_option("#langSelect", "en")
            page.wait_for_function("() => document.querySelector('.preset-field > span').textContent === 'Watermark Preset'")
            page.select_option("#langSelect", "zh")
            page.wait_for_function("() => document.querySelector('.preset-field > span').textContent === '水印模板'")

            page.set_input_files("#fileInput", str(png))
            page.wait_for_selector("#fileList .file-item", timeout=10000)
            page.wait_for_selector("#previewStage canvas", state="visible", timeout=60000)
            page.wait_for_function("() => !document.querySelector('#runBtn').disabled", timeout=30000)

            page.click("#runBtn")
            page.wait_for_selector("#resultList a.js-dl-pdf", timeout=90000)
            page.wait_for_selector("#zipBtn[href]", timeout=30000)
            summary = page.text_content("#resultSummary") or ""
            assert "成功 1" in summary, summary
            assert page.locator("#resultList .result-fail").count() == 0

            browser.close()

    real_errors = [e for e in errors if "favicon" not in e.lower()]
    if real_errors:
        print(json.dumps({"ok": False, "errors": real_errors}, ensure_ascii=False, indent=2))
        return 1
    print("SMOKE_TEST_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
