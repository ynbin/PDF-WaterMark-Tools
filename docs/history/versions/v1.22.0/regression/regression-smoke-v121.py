#!/usr/bin/env python3
"""v1.17.0 regression smoke test.

Copied from the v1.15.0 regression suite and updated for v1.17.0 (PDF encryption + SHA-256).
Covers existing import, generation, filtering, keyboard, mobile and cancellation flows.
"""
from pathlib import Path
import base64
import json
import struct
import tempfile
import zlib

from playwright.sync_api import sync_playwright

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


def main() -> int:
    errors = []
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        alpha = td_path / "alpha.png"
        zeta = td_path / "zeta.png"
        broken = td_path / "broken.png"
        dup = td_path / "dup.png"
        empty = td_path / "empty.png"
        unsupported = td_path / "notes.txt"
        system_file = td_path / "Thumbs.db"
        make_png(alpha)
        make_png(zeta)
        make_png(dup)
        broken.write_text("not a real png", encoding="utf-8")
        empty.write_bytes(b"")
        unsupported.write_text("unsupported", encoding="utf-8")
        system_file.write_bytes(b"system")
        png_b64 = base64.b64encode(alpha.read_bytes()).decode("ascii")

        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=CHROMIUM,
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )

            # Main desktop page: preflight, generation, result filter, shortcuts.
            context = browser.new_context(
                viewport={"width": 1366, "height": 960},
                permissions=["clipboard-read", "clipboard-write"],
            )
            page = context.new_page()
            page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))

            def on_console(msg):
                if msg.type != "error":
                    return
                # 损坏 PNG 负向用例会触发转换器预期解码日志，不属于页面脚本错误。
                if "图片解码失败" in msg.text or "[Converter] 原始错误" in msg.text:
                    return
                errors.append(f"console.{msg.type}: {msg.text}")

            page.on("console", on_console)
            page.goto(HTML.as_uri(), wait_until="load", timeout=60000)
            page.wait_for_selector("#runBtn", timeout=10000)
            page.wait_for_function("() => !!window.AppI18nRefresh", timeout=10000)
            assert page.text_content("#appVersion") == "v1.22.0"
            assert page.evaluate("""() => {
                const required = ['pdfjsLib', 'PDFLib', 'PDFEncrypt', 'XLSX', 'html2canvas', 'MiniZip', 'Watermark', 'Converter', 'OfflineDL', 'I18n'];
                return required.every((k) => !!window[k]);
            }""")
            assert page.evaluate("() => typeof window.MiniZip.build === 'function' && typeof window.Converter.canvasesToPdf === 'function'")
            assert page.evaluate("() => typeof window.JSZip === 'undefined'")
            for selector in [
                "#shortcutHelpBtn", "#shortcutHelpModal", "#cancelRunBtn",
                "#resultFilter", "#resultSearch", "#resultFilterCount",
                "#importPreflight", "#clearImportIssuesBtn",
                "#autoRetryFailed", "#completionNotify",
            ]:
                assert page.locator(selector).count() == 1, selector

            page.select_option("#langSelect", "en")
            assert page.text_content("#shortcutHelpBtn") == "Shortcuts"
            assert page.text_content("#resultFilter option[value='fail']") == "Failed only"
            page.select_option("#langSelect", "zh")
            assert page.text_content("#shortcutHelpBtn") == "快捷键"

            # Shortcut help dialog and keyboard behavior.
            page.click("#shortcutHelpBtn")
            page.wait_for_selector("#shortcutHelpModal:not([hidden])", timeout=10000)
            assert page.get_attribute("#shortcutHelpModal .modal-dialog", "role") == "dialog"
            assert page.get_attribute("#shortcutHelpModal .modal-dialog", "aria-modal") == "true"
            assert page.evaluate("() => document.activeElement.id") == "shortcutHelpClose"
            page.keyboard.press("Escape")
            page.wait_for_selector("#shortcutHelpModal", state="hidden", timeout=10000)
            page.keyboard.press("?")
            page.wait_for_selector("#shortcutHelpModal:not([hidden])", timeout=10000)
            page.click("#shortcutHelpClose")
            page.wait_for_selector("#shortcutHelpModal", state="hidden", timeout=10000)
            page.keyboard.press("/")
            page.wait_for_function("() => document.activeElement && document.activeElement.id === 'fileSearch'", timeout=10000)

            # Import preflight: unsupported, system file, empty file, then duplicate.
            page.set_input_files("#fileInput", [str(unsupported), str(system_file), str(empty), str(dup)])
            page.wait_for_selector("#importPreflight:not([hidden])", timeout=10000)
            page.wait_for_function(
                "() => document.querySelectorAll('#importIssueList li').length === 3",
                timeout=10000,
            )
            issue_text = page.text_content("#importIssueList")
            assert "notes.txt" in issue_text and "不支持" in issue_text
            assert "Thumbs.db" in issue_text and "忽略" in issue_text
            assert "empty.png" in issue_text and "空文件" in issue_text
            assert page.locator("#fileList .file-item").count() == 1
            page.click("#clearImportIssuesBtn")
            page.wait_for_selector("#importPreflight", state="hidden", timeout=10000)

            page.set_input_files("#fileInput", [str(dup)])
            page.wait_for_function(
                "() => !document.querySelector('#importPreflight').hidden && "
                "document.querySelectorAll('#importIssueList li').length === 1",
                timeout=10000,
            )
            duplicate_text = page.text_content("#importIssueList")
            assert "dup.png" in duplicate_text and "重复" in duplicate_text
            assert page.locator("#fileList .file-item").count() == 1
            page.click("#clearImportIssuesBtn")

            # Add normal and broken files; queue currently contains dup.png.
            page.set_input_files("#fileInput", [str(alpha), str(zeta), str(broken)])
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 4", timeout=10000)
            page.wait_for_function("() => !document.querySelector('#runBtn').disabled", timeout=30000)
            page.select_option("#pdfSecurityMode", "none")
            page.click("#runBtn")
            page.wait_for_selector("#resultList .result-fail", timeout=90000)
            page.wait_for_function("() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 3", timeout=90000)
            page.wait_for_function("() => !document.querySelector('#retryFailedBtn').disabled", timeout=10000)
            assert page.locator("#resultList .result-row").count() == 4

            # Result status filter and keyword search are display-only.
            page.select_option("#resultFilter", "fail")
            page.wait_for_function("() => document.querySelectorAll('#resultList .result-row').length === 1", timeout=10000)
            assert "显示 1/4" in page.text_content("#resultFilterCount")
            page.fill("#resultSearch", "alpha")
            page.wait_for_selector("#resultList .result-empty-filter", timeout=10000)
            assert page.locator("#resultList .result-row").count() == 0
            page.fill("#resultSearch", "")
            page.select_option("#resultFilter", "ok")
            page.wait_for_function("() => document.querySelectorAll('#resultList .result-row').length === 3", timeout=10000)
            page.fill("#resultSearch", "alpha")
            page.wait_for_function("() => document.querySelectorAll('#resultList .result-row').length === 1", timeout=10000)
            assert "alpha" in page.text_content("#resultList .result-name")
            page.fill("#resultSearch", "")
            page.select_option("#resultFilter", "all")
            page.wait_for_function("() => document.querySelectorAll('#resultList .result-row').length === 4", timeout=10000)

            # Filter preference persists across reload.
            page.select_option("#resultFilter", "fail")
            page.reload(wait_until="load", timeout=60000)
            page.wait_for_selector("#resultFilter", state="attached", timeout=10000)
            assert page.input_value("#resultFilter") == "fail"
            context.close()

            # Mobile context: no horizontal overflow and key controls are usable.
            mobile = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            mpage = mobile.new_page()
            mpage.on("pageerror", lambda exc: errors.append(f"mobile pageerror: {exc}"))
            mpage.goto(HTML.as_uri(), wait_until="load", timeout=60000)
            mpage.wait_for_selector("#runBtn", timeout=10000)
            assert mpage.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
            run_box = mpage.locator("#runBtn").bounding_box()
            assert run_box and run_box["height"] >= 40
            assert mpage.locator("#shortcutHelpBtn").is_visible()
            mpage.click("#shortcutHelpBtn")
            mpage.wait_for_selector("#shortcutHelpModal:not([hidden])", timeout=10000)
            modal_box = mpage.locator("#shortcutHelpModal .modal-dialog").bounding_box()
            assert modal_box and modal_box["width"] <= 390
            assert mpage.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
            mpage.keyboard.press("Escape")
            mpage.wait_for_selector("#shortcutHelpModal", state="hidden", timeout=10000)
            mobile.close()

            # Cancellation context: cooperative stop at file boundary.
            cancel_context = browser.new_context(viewport={"width": 1366, "height": 960})
            cpage = cancel_context.new_page()
            cpage.on("pageerror", lambda exc: errors.append(f"cancel pageerror: {exc}"))
            cpage.goto(HTML.as_uri(), wait_until="load", timeout=60000)
            cpage.wait_for_selector("#runBtn", timeout=10000)
            cpage.set_input_files("#fileInput", [str(alpha), str(zeta), str(dup)])
            cpage.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 3", timeout=10000)
            cpage.evaluate(
                """() => {
                    const original = window.Converter.fileToCanvases.bind(window.Converter);
                    window.Converter.fileToCanvases = async function (file, dpi) {
                        await new Promise(resolve => setTimeout(resolve, 1200));
                        return original(file, dpi);
                    };
                }"""
            )
            cpage.wait_for_function("() => !document.querySelector('#runBtn').disabled", timeout=30000)
            cpage.select_option("#pdfSecurityMode", "none")
            cpage.click("#runBtn")
            cpage.wait_for_selector("#cancelRunBtn:not([hidden])", timeout=10000)
            cpage.click("#cancelRunBtn")
            cpage.wait_for_selector("#cancelRunBtn", state="hidden", timeout=90000)
            cpage.wait_for_function("() => document.querySelector('#statusText').textContent.includes('已停止')", timeout=10000)
            assert cpage.locator("#resultList a.js-dl-pdf").count() >= 1
            assert cpage.locator("#resultList .result-fail").count() == 0
            cancel_context.close()

            browser.close()

    real_errors = [e for e in errors if "favicon" not in e.lower()]
    if real_errors:
        print(json.dumps({"ok": False, "errors": real_errors}, ensure_ascii=False, indent=2))
        return 1
    print("SMOKE_TEST_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
