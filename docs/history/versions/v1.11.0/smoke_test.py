#!/usr/bin/env python3
"""v1.11.0 Playwright smoke test.

Covers the five selected schemes:
1. Batch duplicate-name strategy: skip and overwrite/ZIP dedupe
2. Result selection and selected-result ZIP
3. One-click reset of all local settings
4. Local run history summary
5. Image viewer paging and zoom

Also checks version, i18n, offline requests, page errors and mobile layout.
"""
from pathlib import Path
import base64
import json
import struct
import tempfile
import zipfile
import zlib

from playwright.sync_api import sync_playwright
from reportlab.pdfgen import canvas as pdf_canvas

PROJECT = Path("/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版")
HTML = PROJECT / "pdf-watermark-tool.html"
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


def make_two_page_pdf(path: Path) -> None:
    c = pdf_canvas.Canvas(str(path), pagesize=(300, 400))
    c.drawString(50, 350, "v1.11 smoke page one")
    c.showPage()
    c.drawString(50, 350, "v1.11 smoke page two")
    c.showPage()
    c.save()


def main() -> int:
    errors = []
    external_requests = []
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        alpha = td_path / "alpha.png"
        zeta = td_path / "zeta.png"
        two_page_pdf = td_path / "two-page.pdf"
        make_png(alpha)
        make_png(zeta)
        make_two_page_pdf(two_page_pdf)

        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=CHROMIUM,
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )

            context = browser.new_context(
                viewport={"width": 1366, "height": 960},
                permissions=["clipboard-read", "clipboard-write"],
                accept_downloads=True,
            )
            page = context.new_page()
            page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
            page.on("request", lambda req: external_requests.append(req.url)
                    if req.url.startswith(("http://", "https://")) else None)

            def on_console(msg):
                if msg.type != "error":
                    return
                if "图片解码失败" in msg.text or "[Converter] 原始错误" in msg.text:
                    return
                errors.append(f"console.{msg.type}: {msg.text}")

            page.on("console", on_console)
            page.goto(HTML.as_uri(), wait_until="load", timeout=60000)
            page.wait_for_selector("#runBtn", timeout=10000)
            page.wait_for_function("() => !!window.AppI18nRefresh", timeout=10000)

            assert page.text_content("#appVersion") == "v1.11.0"
            for selector in [
                "#outputConflict", "#resetAllSettingsBtn", "#selectAllResults",
                "#zipSelectedBtn", "#historyBtn", "#historyPanel", "#historyList",
                "#clearHistoryBtn", "#imgPrevBtn", "#imgNextBtn", "#imgZoomOutBtn",
                "#imgZoomInBtn", "#imgZoomResetBtn", "#imgPageLabel", "#imgZoomLabel",
            ]:
                assert page.locator(selector).count() == 1, selector

            assert page.input_value("#outputConflict") == "rename"
            page.select_option("#langSelect", "en")
            assert page.text_content("#zipSelectedBtn") == "Download Selected ZIP"
            assert page.text_content("#historyBtn") == "Run History"
            assert page.text_content("#resetAllSettingsBtn") == "Reset All Settings"
            page.select_option("#langSelect", "zh")
            assert page.text_content("#zipSelectedBtn") == "打包选中 ZIP"

            # Skip strategy: fixed output name, two source files -> one success, one skipped.
            page.fill("#pdfNameTemplate", "same.pdf")
            page.select_option("#outputConflict", "skip")
            page.set_input_files("#fileInput", [str(alpha), str(zeta)])
            page.wait_for_function("() => !document.querySelector('#runBtn').disabled", timeout=30000)
            page.click("#runBtn")
            page.wait_for_selector("#resultList .result-skip", timeout=90000)
            page.wait_for_function(
                "() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 1",
                timeout=90000,
            )
            assert page.locator("#resultList .result-row").count() == 2
            assert "跳过 1" in page.text_content("#resultSummary")

            # Local run history is summary-only and opens from the result toolbar.
            page.click("#historyBtn")
            page.wait_for_selector("#historyPanel:not([hidden])", timeout=10000)
            page.wait_for_selector("#historyList .history-item", timeout=10000)
            history_text = page.text_content("#historyList")
            assert "v1.11.0" in history_text and "生成" in history_text

            # Selected-result ZIP uses the real blob download link.
            page.check("#resultList .result-select")
            page.wait_for_selector("#zipSelectedBtn[href]", timeout=10000)
            with page.expect_download(timeout=30000) as download_info:
                page.click("#zipSelectedBtn")
            selected_download = download_info.value
            assert selected_download.suggested_filename.startswith("watermark-selected_")
            selected_zip = td_path / "selected.zip"
            selected_download.save_as(str(selected_zip))
            assert zipfile.is_zipfile(selected_zip)
            with zipfile.ZipFile(selected_zip) as zf:
                assert zf.namelist() == ["same.pdf"]

            # Overwrite strategy: both succeed; main ZIP dedupes identical entry names.
            page.select_option("#outputConflict", "overwrite")
            page.click("#runBtn")
            page.wait_for_function(
                "() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 2",
                timeout=90000,
            )
            page.wait_for_selector("#zipBtn[href]", timeout=30000)
            assert page.locator("#resultList .result-skip").count() == 0
            with page.expect_download(timeout=30000) as download_info:
                page.click("#zipBtn")
            main_download = download_info.value
            main_zip = td_path / "main-overwrite.zip"
            main_download.save_as(str(main_zip))
            assert zipfile.is_zipfile(main_zip)
            with zipfile.ZipFile(main_zip) as zf:
                assert zf.namelist() == ["same.pdf"]

            # Select-all checkbox updates all visible successful rows.
            page.click("#selectAllResults")
            page.wait_for_function(
                "() => Array.from(document.querySelectorAll('#resultList .result-select'))"
                ".every(cb => cb.checked)",
                timeout=10000,
            )
            assert page.get_attribute("#zipSelectedBtn", "href", timeout=10000).startswith("blob:")

            # Persistence across reload.
            page.reload(wait_until="load", timeout=60000)
            page.wait_for_selector("#runBtn", timeout=10000)
            assert page.input_value("#outputConflict") == "overwrite"
            page.click("#historyBtn")
            page.wait_for_selector("#historyList .history-item", timeout=10000)
            assert page.locator("#historyList .history-item").count() >= 2

            # Reset all local settings: confirm dialog, reload, known keys removed.
            page.once("dialog", lambda dialog: dialog.accept())
            page.click("#resetAllSettingsBtn")
            page.wait_for_load_state("load", timeout=60000)
            page.wait_for_selector("#runBtn", timeout=10000)
            assert page.input_value("#outputConflict") == "rename"
            assert page.evaluate("() => localStorage.getItem('wb-image-pdf-name-settings-v1')") is None
            assert page.evaluate("() => localStorage.getItem('wb-image-pdf-run-history-v1')") is None
            context.close()

            # Image viewer: two-page PDF paging and zoom.
            viewer_context = browser.new_context(viewport={"width": 1366, "height": 960})
            vpage = viewer_context.new_page()
            vpage.on("pageerror", lambda exc: errors.append(f"viewer pageerror: {exc}"))
            vpage.goto(HTML.as_uri(), wait_until="load", timeout=60000)
            vpage.wait_for_selector("#runBtn", timeout=10000)
            vpage.set_input_files("#fileInput", [str(two_page_pdf)])
            vpage.wait_for_function("() => !document.querySelector('#runBtn').disabled", timeout=30000)
            vpage.click("#runBtn")
            vpage.wait_for_selector("#resultList .js-save-img", timeout=90000)
            vpage.click("#resultList .js-save-img")
            vpage.wait_for_selector("#imgViewer:not([hidden])", timeout=10000)
            assert vpage.text_content("#imgPageLabel") == "1/2"
            assert vpage.text_content("#imgZoomLabel") == "100%"
            vpage.click("#imgZoomInBtn")
            assert vpage.text_content("#imgZoomLabel") == "110%"
            vpage.click("#imgNextBtn")
            assert vpage.text_content("#imgPageLabel") == "2/2"
            assert vpage.locator("#imgNextBtn").is_disabled()
            vpage.click("#imgPrevBtn")
            assert vpage.text_content("#imgPageLabel") == "1/2"
            vpage.click("#imgZoomResetBtn")
            assert vpage.text_content("#imgZoomLabel") == "100%"
            vpage.keyboard.press("ArrowRight")
            assert vpage.text_content("#imgPageLabel") == "2/2"
            vpage.keyboard.press("Escape")
            vpage.wait_for_selector("#imgViewer", state="hidden", timeout=10000)
            viewer_context.close()

            # Mobile layout: new controls do not create horizontal overflow.
            mobile = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            mpage = mobile.new_page()
            mpage.on("pageerror", lambda exc: errors.append(f"mobile pageerror: {exc}"))
            mpage.goto(HTML.as_uri(), wait_until="load", timeout=60000)
            mpage.wait_for_selector("#runBtn", timeout=10000)
            assert mpage.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
            assert mpage.locator("#outputConflict").is_visible()
            mobile.close()

            browser.close()

    if external_requests:
        errors.append("external requests: " + ", ".join(external_requests[:10]))
    real_errors = [e for e in errors if "favicon" not in e.lower()]
    if real_errors:
        print(json.dumps({"ok": False, "errors": real_errors}, ensure_ascii=False, indent=2))
        return 1
    print("SMOKE_TEST_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
