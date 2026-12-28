#!/usr/bin/env python3
"""v1.9.0 Playwright smoke test.

Covers the five selected schemes:
1. Failed-item one-click retry
2. Batch progress detail
3. File list search and sorting
4. Failed-error diagnostic copy
5. Dark mode persistence
"""
from pathlib import Path
import base64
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
        td_path = Path(td)
        alpha = td_path / "alpha.png"
        zeta = td_path / "zeta.png"
        broken = td_path / "broken.png"
        make_png(alpha)
        make_png(zeta)
        broken.write_text("not a real png", encoding="utf-8")
        png_b64 = base64.b64encode(alpha.read_bytes()).decode("ascii")

        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=CHROMIUM,
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )
            context = browser.new_context(
                viewport={"width": 1366, "height": 960},
                permissions=["clipboard-read", "clipboard-write"],
            )
            page = context.new_page()
            page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
            def on_console(msg):
                if msg.type != "error":
                    return
                # 损坏 PNG 负向用例会触发转换器预期的解码日志，不属于页面脚本错误。
                if "图片解码失败" in msg.text or "[Converter] 原始错误" in msg.text:
                    return
                errors.append(f"console.{msg.type}: {msg.text}")

            page.on("console", on_console)

            page.goto(HTML.as_uri(), wait_until="load", timeout=60000)
            page.wait_for_selector("#runBtn", timeout=10000)
            page.wait_for_function("() => !!window.AppI18nRefresh", timeout=10000)
            assert page.text_content("#appVersion") == "v1.9.0"
            for selector in ["#themeToggleBtn", "#fileSearch", "#fileSort", "#progressDetail", "#retryFailedBtn"]:
                assert page.locator(selector).count() == 1, selector

            # 5. Dark mode toggle, persistence, computed background and i18n label.
            assert page.eval_on_selector("html", "el => el.dataset.theme") == "light"
            page.click("#themeToggleBtn")
            page.wait_for_function("() => document.documentElement.dataset.theme === 'dark'", timeout=10000)
            assert page.eval_on_selector("html", "el => el.dataset.theme") == "dark"
            assert page.eval_on_selector("body", "el => getComputedStyle(el).backgroundColor") == "rgb(20, 24, 28)"
            assert page.text_content("#themeToggleBtn") == "浅色模式"
            assert page.evaluate("() => localStorage.getItem('wb-image-pdf-theme-v1')") == "dark"
            page.reload(wait_until="load", timeout=60000)
            page.wait_for_selector("#themeToggleBtn", timeout=10000)
            assert page.eval_on_selector("html", "el => el.dataset.theme") == "dark"
            page.select_option("#langSelect", "en")
            assert page.text_content("#themeToggleBtn") == "Light mode"
            page.select_option("#langSelect", "zh")

            # 3. Sort preference persistence and display-only search/sort.
            page.select_option("#fileSort", "nameAsc")
            assert page.evaluate("() => localStorage.getItem('wb-image-pdf-file-sort-v1')") == "nameAsc"
            page.reload(wait_until="load", timeout=60000)
            page.wait_for_selector("#fileSort", timeout=10000)
            assert page.input_value("#fileSort") == "nameAsc"

            page.set_input_files("#fileInput", [str(alpha), str(zeta), str(broken)])
            page.wait_for_selector("#fileList .file-item", timeout=10000)
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 3", timeout=10000)
            page.select_option("#fileSort", "nameDesc")
            page.wait_for_function(
                "() => Array.from(document.querySelectorAll('#fileList .file-name')).map(e => e.textContent).join('|') === 'zeta.png|broken.png|alpha.png'",
                timeout=10000,
            )
            page.fill("#fileSearch", "alpha")
            page.wait_for_function(
                "() => document.querySelectorAll('#fileList .file-item').length === 1 && document.querySelector('#fileList .file-name').textContent === 'alpha.png'",
                timeout=10000,
            )
            assert "显示 1" in page.text_content("#fileCount")
            page.fill("#fileSearch", "")
            page.select_option("#fileSort", "default")
            page.wait_for_function(
                "() => Array.from(document.querySelectorAll('#fileList .file-name')).map(e => e.textContent).join('|') === 'alpha.png|zeta.png|broken.png'",
                timeout=10000,
            )

            # Normal batch generation with one invalid source.
            page.wait_for_function("() => !document.querySelector('#runBtn').disabled", timeout=30000)
            assert page.locator("#retryFailedBtn").is_disabled()
            page.click("#runBtn")
            page.wait_for_selector("#resultList .result-fail", timeout=90000)
            page.wait_for_function("() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 2", timeout=90000)
            page.wait_for_function("() => !document.querySelector('#retryFailedBtn').disabled", timeout=10000)
            assert "已完成 3/3" in page.text_content("#progressDetail")
            assert page.locator("#resultList .result-fail").count() == 1

            # 4. Copy diagnostic from the failed row.
            page.click("#resultList .js-copy-error")
            page.wait_for_function("() => document.querySelector('#statusText').textContent.includes('已复制')", timeout=10000)
            clipboard = page.evaluate("async () => await navigator.clipboard.readText()")
            assert "v1.9.0" in clipboard
            assert "broken.png" in clipboard
            assert "错误" in clipboard
            assert "图片已损坏" in clipboard

            # 1. Retry only the failed item after making the converter recoverable.
            page.evaluate(
                """async (b64) => {
                    const binary = atob(b64);
                    const bytes = new Uint8Array(binary.length);
                    for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
                    window.__validPngFile = new File([bytes], 'alpha.png', { type: 'image/png' });
                    const original = window.Converter.fileToCanvases.bind(window.Converter);
                    window.Converter.fileToCanvases = async function (file, dpi) {
                        if (String(file.name).includes('broken')) return original(window.__validPngFile, dpi);
                        return original(file, dpi);
                    };
                }""",
                png_b64,
            )
            page.click("#retryFailedBtn")
            page.wait_for_function(
                "() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 3 && document.querySelector('#retryFailedBtn').disabled",
                timeout=90000,
            )
            assert page.locator("#resultList .result-fail").count() == 0
            assert "已完成 1/1" in page.text_content("#progressDetail")
            assert page.locator("#resultList .js-copy-error").count() == 0

            browser.close()

    real_errors = [e for e in errors if "favicon" not in e.lower()]
    if real_errors:
        print(json_dumps(real_errors))
        return 1
    print("SMOKE_TEST_PASSED")
    return 0


def json_dumps(value):
    import json
    return json.dumps({"ok": False, "errors": value}, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    raise SystemExit(main())
