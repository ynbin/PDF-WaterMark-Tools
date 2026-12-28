#!/usr/bin/env python3
"""v1.12.0 Playwright smoke test.

Covers the five selected schemes:
1. Manual file queue reordering
2. Cooperative pause/resume at file boundaries
3. Pre-flight queue health summary
4. Result detail modal
5. In-app generated PDF viewer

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
    c.drawString(50, 350, "v1.12 smoke page one")
    c.showPage()
    c.drawString(50, 350, "v1.12 smoke page two")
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
        six_pngs = []
        for i in range(6):
            p = td_path / f"batch-{i}.png"
            make_png(p, 100 + i * 10, 70 + i * 5)
            six_pngs.append(p)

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

            assert page.text_content("#appVersion") == "v1.12.0"
            for selector in [
                "#pauseRunBtn", "#queueHealth", "#queueInspectBtn", "#queueHealthSummary",
                "#queueHealthList", "#resultDetailModal", "#resultDetailClose",
                "#detailOutputName", "#detailSourceName", "#detailStatus", "#detailDuration",
                "#detailOutputBytes", "#detailPages", "#detailError", "#pdfViewer",
                "#pdfViewerClose", "#pdfPrevBtn", "#pdfNextBtn", "#pdfZoomOutBtn",
                "#pdfZoomInBtn", "#pdfZoomResetBtn", "#pdfPageLabel", "#pdfZoomLabel",
                "#pdfViewerCanvas",
            ]:
                assert page.locator(selector).count() == 1, selector

            page.select_option("#langSelect", "en")
            assert page.text_content("#queueInspectBtn") == "Inspect Queue"
            assert page.text_content("#pauseRunBtn") == "Pause"
            assert page.text_content("#resultDetailTitle") == "Result Details"
            page.select_option("#langSelect", "zh")
            assert page.text_content("#queueInspectBtn") == "体检队列"

            # Manual reorder: alpha, zeta -> zeta, alpha -> alpha, zeta.
            page.set_input_files("#fileInput", [str(alpha), str(zeta)])
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 2", timeout=30000)
            assert page.locator("#fileList .file-name").nth(0).text_content() == "alpha.png"
            page.locator("#fileList .file-move-down").nth(0).click()
            page.wait_for_function(
                "() => document.querySelector('#fileList .file-name').textContent === 'zeta.png'",
                timeout=10000,
            )
            page.locator("#fileList .file-move-up").nth(1).click()
            page.wait_for_function(
                "() => document.querySelector('#fileList .file-name').textContent === 'alpha.png'",
                timeout=10000,
            )

            # Queue health: two PNGs and a two-page PDF.
            page.set_input_files("#fileInput", [str(two_page_pdf)])
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 3", timeout=30000)
            page.click("#queueInspectBtn")
            page.wait_for_function(
                "() => document.querySelector('#queueHealthSummary').textContent.includes('PDF 2 页')"
                " && document.querySelector('#queueHealthSummary').textContent.includes('图片 2 个')",
                timeout=30000,
            )
            health_text = page.text_content("#queueHealthSummary")
            assert "3 个文件" in health_text
            assert page.locator("#queueHealthList .queue-health-item").count() == 3

            # Pause/resume: slow conversion makes the file-boundary pause deterministic.
            page.click("#clearBtn")
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 0", timeout=10000)
            page.set_input_files("#fileInput", [str(p) for p in six_pngs])
            page.wait_for_function("() => !document.querySelector('#runBtn').disabled", timeout=30000)
            page.evaluate(
                """() => {
                    const original = window.Converter.fileToCanvases;
                    Object.defineProperty(window.Converter, 'fileToCanvases', {
                        configurable: true,
                        writable: true,
                        value: async function (...args) {
                            window.__delayCalls = (window.__delayCalls || 0) + 1;
                            await new Promise(resolve => setTimeout(resolve, 350));
                            return original.apply(this, args);
                        }
                    });
                }"""
            )
            page.click("#runBtn")
            page.wait_for_selector("#pauseRunBtn:not([hidden])", timeout=30000)
            page.wait_for_function("() => (window.__delayCalls || 0) >= 1", timeout=30000)
            page.click("#pauseRunBtn")
            page.wait_for_function(
                "() => document.querySelector('#pauseRunBtn').textContent === '继续'",
                timeout=10000,
            )
            page.wait_for_selector("#statusText", timeout=10000)
            assert "已暂停" in page.text_content("#statusText")
            paused_calls = page.evaluate("() => window.__delayCalls || 0")
            page.wait_for_timeout(1200)
            assert page.evaluate("() => window.__delayCalls || 0") == paused_calls
            page.click("#pauseRunBtn")
            page.wait_for_selector("#pauseRunBtn", state="hidden", timeout=90000)
            page.wait_for_function(
                "() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 6",
                timeout=90000,
            )

            # Result detail modal.
            page.locator("#resultList .js-result-detail").first.click()
            page.wait_for_selector("#resultDetailModal:not([hidden])", timeout=10000)
            assert page.text_content("#detailOutputName").endswith(".pdf")
            assert "batch-" in page.text_content("#detailSourceName")
            assert page.text_content("#detailStatus") == "成功"
            assert page.text_content("#detailOutputBytes") != "无"
            assert page.text_content("#detailPages") == "1"
            assert page.text_content("#detailError") == "无"
            page.click("#resultDetailClose")
            page.wait_for_selector("#resultDetailModal", state="hidden", timeout=10000)

            # In-app PDF viewer.
            page.locator("#resultList .js-view-pdf").first.click()
            page.wait_for_selector("#pdfViewer:not([hidden])", timeout=10000)
            page.wait_for_function(
                "() => document.querySelector('#pdfViewerCanvas').width > 0",
                timeout=30000,
            )
            assert page.text_content("#pdfPageLabel") == "1/1"
            assert page.locator("#pdfNextBtn").is_disabled()
            page.click("#pdfZoomInBtn")
            page.wait_for_function(
                "() => document.querySelector('#pdfZoomLabel').textContent === '110%'",
                timeout=10000,
            )
            page.click("#pdfZoomResetBtn")
            page.wait_for_function(
                "() => document.querySelector('#pdfZoomLabel').textContent === '100%'",
                timeout=10000,
            )
            page.keyboard.press("Escape")
            page.wait_for_selector("#pdfViewer", state="hidden", timeout=10000)

            context.close()

            # Mobile layout: queue panel and new controls do not overflow.
            mobile = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            mpage = mobile.new_page()
            mpage.on("pageerror", lambda exc: errors.append(f"mobile pageerror: {exc}"))
            mpage.goto(HTML.as_uri(), wait_until="load", timeout=60000)
            mpage.wait_for_selector("#runBtn", timeout=10000)
            mpage.set_input_files("#fileInput", [str(alpha)])
            mpage.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 1", timeout=30000)
            assert mpage.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
            assert mpage.locator("#queueHealth").is_visible()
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
