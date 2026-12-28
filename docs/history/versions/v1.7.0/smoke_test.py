#!/usr/bin/env python3
"""v1.7.0 Playwright smoke test for output naming templates."""
from pathlib import Path
import json
import re
import struct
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
            page.wait_for_selector("#pdfNameTemplate", timeout=10000)
            page.wait_for_function("() => !!window.AppI18nRefresh", timeout=10000)

            assert page.text_content("#appVersion") == "v1.7.0"
            assert page.input_value("#pdfNameTemplate") == "{original}.pdf"
            assert page.input_value("#zipNameTemplate").startswith("图片型PDF水印工具_{date}_{time}")
            assert "PDF：" in (page.text_content("#namePreview") or "")
            assert "ZIP：" in (page.text_content("#namePreview") or "")

            page.select_option("#pdfNamePreset", "watermarked")
            page.wait_for_function("() => document.querySelector('#pdfNameTemplate').value === '{name}-watermarked.pdf'")
            preview = page.text_content("#namePreview") or ""
            assert "示例文件-watermarked.pdf" in preview, preview

            page.fill("#pdfNameTemplate", "{name}_{date}.pdf")
            page.wait_for_function("() => document.querySelector('#pdfNamePreset').value === 'custom'")

            page.reload(wait_until="load", timeout=60000)
            page.wait_for_selector("#pdfNameTemplate", timeout=10000)
            page.wait_for_function("() => document.querySelector('#pdfNameTemplate').value === '{name}_{date}.pdf'")
            assert page.input_value("#pdfNamePreset") == "custom"

            page.click("#nameResetBtn")
            page.wait_for_function("() => document.querySelector('#pdfNameTemplate').value === '{original}.pdf'")
            assert page.input_value("#pdfNamePreset") == "original"
            assert page.input_value("#zipNameTemplate").startswith("图片型PDF水印工具_{date}_{time}")

            page.fill("#pdfNameTemplate", "bad/name.pdf")
            page.wait_for_function("() => document.querySelector('#err-pdfNameTemplate').textContent.length > 0")
            assert page.is_disabled("#runBtn")
            page.fill("#pdfNameTemplate", "{name}-smoke.pdf")
            page.wait_for_function("() => document.querySelector('#err-pdfNameTemplate').textContent === ''")

            page.select_option("#langSelect", "en")
            page.wait_for_function("() => document.querySelector('#namePreview').textContent.startsWith('PDF:')")
            assert page.text_content("#pdfNamePreset option[value='watermarked']") == "Name-watermarked"
            page.select_option("#langSelect", "zh")
            page.wait_for_function("() => document.querySelector('#namePreview').textContent.startsWith('PDF：')")

            page.fill("#zipNameTemplate", "smoke-zip_{date}_{time}.zip")
            page.set_input_files("#fileInput", str(png))
            page.wait_for_selector("#fileList .file-item", timeout=10000)
            page.wait_for_selector("#previewStage canvas", state="visible", timeout=60000)
            page.wait_for_function("() => !document.querySelector('#runBtn').disabled", timeout=30000)

            page.click("#runBtn")
            page.wait_for_selector("#resultList a.js-dl-pdf", timeout=90000)
            page.wait_for_selector("#zipBtn[href]", timeout=30000)

            pdf_download = page.get_attribute("#resultList a.js-dl-pdf", "download")
            zip_download = page.get_attribute("#zipBtn", "download")
            assert pdf_download == "smoke-smoke.pdf", pdf_download
            assert re.fullmatch(r"smoke-zip_\d{8}_\d{6}\.zip", zip_download or ""), zip_download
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
