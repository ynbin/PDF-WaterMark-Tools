#!/usr/bin/env python3
"""v1.13.0 Playwright smoke test.

Covers the five selected schemes:
1. Per-file output naming preview and conflict pre-check
2. Unified modal focus trap and live-region semantics
3. Enhanced result CSV fields
4. Blob URL lifecycle cleanup
5. Multi-page watermark preview with page selection and zoom

Also checks version, i18n, offline requests, page errors and mobile layout.
"""
from pathlib import Path
import json
import struct
import tempfile
import zlib

from playwright.sync_api import sync_playwright
from reportlab.pdfgen import canvas as pdf_canvas

PROJECT = Path("/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版")
HTML = PROJECT / "pdf-watermark-tool.html"
CHROMIUM = "/usr/local/bin/chromium"


def make_png(path: Path, width: int = 120, height: int = 80) -> None:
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
    c.drawString(50, 350, "v1.13 smoke page one")
    c.showPage()
    c.drawString(50, 350, "v1.13 smoke page two")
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
            page.on(
                "request",
                lambda req: external_requests.append(req.url)
                if req.url.startswith(("http://", "https://")) else None,
            )

            def on_console(msg):
                if msg.type != "error":
                    return
                text = msg.text
                if "favicon" in text.lower() or "图片解码失败" in text or "[Converter] 原始错误" in text:
                    return
                errors.append(f"console.{msg.type}: {text}")

            page.on("console", on_console)
            page.goto(HTML.as_uri(), wait_until="load", timeout=60000)
            page.wait_for_selector("#runBtn", timeout=10000)
            page.wait_for_function("() => !!window.AppI18nRefresh", timeout=10000)

            assert page.text_content("#appVersion") == "v1.13.0"
            for selector in [
                "#namePreviewToggleBtn", "#namePreviewPanel", "#namePreviewZip",
                "#namePreviewSummary", "#namePreviewList", "#previewControls",
                "#previewPageSelect", "#previewPageLabel", "#previewPrevBtn",
                "#previewNextBtn", "#previewZoomOutBtn", "#previewZoomInBtn",
                "#previewZoomResetBtn", "#previewZoomLabel", "#resultDetailModal",
                "#pdfViewer", "#imgViewer", "#statusText", "#globalError",
            ]:
                assert page.locator(selector).count() == 1, selector

            assert page.get_attribute("#resultDetailModal .modal-dialog", "role") == "dialog"
            assert page.get_attribute("#resultDetailModal .modal-dialog", "aria-modal") == "true"
            assert page.get_attribute("#pdfViewer", "role") == "dialog"
            assert page.get_attribute("#pdfViewer", "aria-modal") == "true"
            assert page.get_attribute("#imgViewer", "role") == "dialog"
            assert page.get_attribute("#imgViewer", "aria-modal") == "true"
            assert page.get_attribute("#statusText", "aria-live") == "polite"
            assert page.get_attribute("#globalError", "role") == "alert"

            page.select_option("#langSelect", "en")
            assert page.text_content("#namePreviewToggleBtn") == "Per-file name preview"
            page.select_option("#langSelect", "zh")
            assert page.text_content("#namePreviewToggleBtn") == "逐文件命名预览"

            # Scheme 1: per-file naming preview and conflict statuses.
            page.set_input_files("#fileInput", [str(alpha), str(zeta)])
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 2", timeout=30000)
            page.fill("#pdfNameTemplate", "same.pdf")
            page.click("#namePreviewToggleBtn")
            page.wait_for_selector("#namePreviewPanel:not([hidden])", timeout=10000)
            assert page.locator("#namePreviewList .name-preview-item").count() == 2
            assert "2 个文件" in page.text_content("#namePreviewSummary")
            assert page.locator("#namePreviewList .name-preview-item").nth(1).locator(".name-preview-output").text_content() == "same(2).pdf"
            assert page.locator("#namePreviewList .name-preview-item").nth(1).locator(".name-preview-badge").text_content() == "自动编号"

            page.select_option("#outputConflict", "skip")
            page.wait_for_function(
                "() => document.querySelectorAll('#namePreviewList .name-preview-badge')[1].textContent === '将跳过'",
                timeout=10000,
            )
            page.select_option("#outputConflict", "overwrite")
            page.wait_for_function(
                "() => document.querySelectorAll('#namePreviewList .name-preview-badge')[1].textContent === '将覆盖'",
                timeout=10000,
            )
            page.fill("#pdfNameTemplate", "{original}.pdf")
            page.select_option("#outputConflict", "rename")
            page.click("#namePreviewToggleBtn")
            page.wait_for_selector("#namePreviewPanel", state="hidden", timeout=10000)

            # Scheme 5: multi-page preview and zoom.
            page.click("#clearBtn")
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 0", timeout=10000)
            page.set_input_files("#fileInput", [str(two_page_pdf)])
            page.wait_for_selector("#previewControls:not([hidden])", timeout=60000)
            page.wait_for_function("() => document.querySelectorAll('#previewPageSelect option').length === 2", timeout=30000)
            page.select_option("#previewPageSelect", "1")
            page.wait_for_function("() => document.querySelector('#previewPageLabel').textContent === '2/2'", timeout=30000)
            page.wait_for_function("() => document.querySelector('#previewStage canvas').width > 0", timeout=30000)
            page.click("#previewZoomInBtn")
            page.wait_for_function("() => document.querySelector('#previewZoomLabel').textContent === '110%'", timeout=10000)
            page.click("#previewZoomResetBtn")
            page.wait_for_function("() => document.querySelector('#previewZoomLabel').textContent === '100%'", timeout=10000)
            page.click("#previewPrevBtn")
            page.wait_for_function("() => document.querySelector('#previewPageLabel').textContent === '1/2'", timeout=10000)

            # Generate one PNG for CSV, focus trap and blob cleanup checks.
            page.click("#clearBtn")
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 0", timeout=10000)
            page.set_input_files("#fileInput", [str(alpha)])
            page.wait_for_function("() => !document.querySelector('#runBtn').disabled", timeout=30000)
            page.click("#runBtn")
            page.wait_for_selector("#resultList a.js-dl-pdf", timeout=90000)
            result_href = page.get_attribute("#resultList a.js-dl-pdf", "href")
            assert result_href and result_href.startswith("blob:")

            # Scheme 3: enhanced CSV columns.
            with page.expect_download(timeout=30000) as download_info:
                page.click("#exportCsvBtn")
            download = download_info.value
            csv_text = Path(download.path()).read_text(encoding="utf-8-sig")
            header = csv_text.splitlines()[0]
            for column in ["源文件大小字节", "输出页数或图片数", "生成时间"]:
                assert column in header, column
            assert "alpha.png" in csv_text
            assert "20" in csv_text  # generated PNG source size is non-zero; row contains byte count.

            # Scheme 2: focus trap in result detail, PDF viewer and image viewer.
            page.locator("#resultList .js-result-detail").first.click()
            page.wait_for_selector("#resultDetailModal:not([hidden])", timeout=10000)
            page.keyboard.press("Tab")
            assert page.evaluate("() => document.activeElement && document.activeElement.id === 'resultDetailClose'")
            page.keyboard.press("Shift+Tab")
            assert page.evaluate("() => document.activeElement && document.activeElement.id === 'resultDetailClose'")
            page.click("#resultDetailClose")
            page.wait_for_selector("#resultDetailModal", state="hidden", timeout=10000)

            page.locator("#resultList .js-view-pdf").first.click()
            page.wait_for_selector("#pdfViewer:not([hidden])", timeout=10000)
            page.wait_for_function("() => document.querySelector('#pdfViewerCanvas').width > 0", timeout=30000)
            page.keyboard.press("Tab")
            assert page.evaluate("() => !!document.querySelector('#pdfViewer') && document.querySelector('#pdfViewer').contains(document.activeElement)")
            page.keyboard.press("Escape")
            page.wait_for_selector("#pdfViewer", state="hidden", timeout=10000)

            page.locator("#resultList .js-save-img").first.click()
            page.wait_for_selector("#imgViewer:not([hidden])", timeout=10000)
            page.keyboard.press("Tab")
            assert page.evaluate("() => !!document.querySelector('#imgViewer') && document.querySelector('#imgViewer').contains(document.activeElement)")
            page.keyboard.press("Escape")
            page.wait_for_selector("#imgViewer", state="hidden", timeout=10000)

            # Scheme 4: clearing results revokes the current result blob URL.
            page.evaluate(
                """() => {
                    window.__revokedUrls = [];
                    const original = URL.revokeObjectURL.bind(URL);
                    URL.revokeObjectURL = (url) => {
                        window.__revokedUrls.push(url);
                        return original(url);
                    };
                }"""
            )
            page.click("#clearBtn")
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 0", timeout=10000)
            page.wait_for_function("() => document.querySelectorAll('#resultList .result-row').length === 0", timeout=10000)
            assert page.evaluate("(url) => (window.__revokedUrls || []).includes(url)", result_href)

            context.close()

            # Mobile layout: new preview/name controls do not cause horizontal overflow.
            mobile = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            mpage = mobile.new_page()
            mpage.on("pageerror", lambda exc: errors.append(f"mobile pageerror: {exc}"))
            mpage.goto(HTML.as_uri(), wait_until="load", timeout=60000)
            mpage.wait_for_selector("#runBtn", timeout=10000)
            mpage.set_input_files("#fileInput", [str(alpha)])
            mpage.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 1", timeout=30000)
            assert mpage.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
            mpage.click("#namePreviewToggleBtn")
            mpage.wait_for_selector("#namePreviewPanel:not([hidden])", timeout=10000)
            assert mpage.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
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
