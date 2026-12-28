#!/usr/bin/env python3
"""v1.15.0 Playwright smoke test.

Covers the five selected schemes:
1. ZIP output manifest.json
2. Keyboard queue sorting (Alt+ArrowUp/Down)
3. Automatic retry with exponential backoff
4. Local completion notification
5. Duplicate content fingerprint detection

Also checks version, offline requests, page errors and new controls.
"""
from pathlib import Path
import json
import struct
import tempfile
import zipfile
import zlib

from playwright.sync_api import sync_playwright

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


def file_order(page) -> list[str]:
    return page.evaluate(
        "() => Array.from(document.querySelectorAll('#fileList .file-item .file-name'))"
        ".map((node) => node.textContent.trim())"
    )


def main() -> int:
    errors = []
    external_requests = []
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        alpha = td_path / "alpha.png"
        zeta = td_path / "zeta.png"
        duplicate = td_path / "duplicate-alpha.png"
        retry_file = td_path / "retry.png"
        notify_file = td_path / "notify.png"
        make_png(alpha)
        make_png(zeta)
        duplicate.write_bytes(alpha.read_bytes())
        make_png(retry_file)
        make_png(notify_file)

        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=CHROMIUM,
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )
            context = browser.new_context(
                viewport={"width": 1366, "height": 960},
                permissions=["clipboard-read", "clipboard-write", "notifications"],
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

            assert page.text_content("#appVersion") == "v1.15.0"
            for selector in [
                "#autoRetryFailed", "#completionNotify", "#fileList",
                "#queueInspectBtn", "#zipBtn", "#zipSelectedBtn",
            ]:
                assert page.locator(selector).count() == 1, selector
            assert "Alt + ↑/↓" in page.text_content("#shortcutHelpModal")
            page.select_option("#langSelect", "en")
            assert page.text_content("#autoRetryFailed + span") == "Auto retry failures"
            assert page.text_content("#completionNotify + span") == "Completion notification"
            page.select_option("#langSelect", "zh")
            assert page.text_content("#autoRetryFailed + span") == "失败自动重试"

            # Scheme 2: keyboard queue sorting.
            page.set_input_files("#fileInput", [str(alpha), str(zeta)])
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 2", timeout=30000)
            assert file_order(page) == ["alpha.png", "zeta.png"]
            page.locator("#fileList .file-item").first.focus()
            page.keyboard.press("Alt+ArrowDown")
            page.wait_for_function(
                "() => Array.from(document.querySelectorAll('#fileList .file-name')).map(n => n.textContent.trim())[0] === 'zeta.png'",
                timeout=10000,
            )
            assert file_order(page) == ["zeta.png", "alpha.png"]
            page.keyboard.press("Alt+ArrowUp")
            page.wait_for_function(
                "() => Array.from(document.querySelectorAll('#fileList .file-name')).map(n => n.textContent.trim())[0] === 'alpha.png'",
                timeout=10000,
            )
            assert file_order(page) == ["alpha.png", "zeta.png"]

            # Scheme 5: SHA-256 content fingerprint duplicate warning.
            page.click("#clearBtn")
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 0", timeout=10000)
            page.set_input_files("#fileInput", [str(alpha), str(duplicate)])
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 2", timeout=30000)
            page.click("#queueInspectBtn")
            page.wait_for_selector(".queue-health-item.is-duplicate", timeout=30000)
            queue_text = page.text_content("#queueHealthList")
            assert "1 组内容相同文件" in queue_text, queue_text
            assert "alpha.png" in queue_text and "duplicate-alpha.png" in queue_text, queue_text
            assert "不会自动删除" in queue_text

            # Scheme 3: automatic retry after one injected transient failure.
            page.click("#clearBtn")
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 0", timeout=10000)
            page.set_input_files("#fileInput", [str(retry_file)])
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 1", timeout=30000)
            page.evaluate(
                """() => {
                    const original = window.Converter.fileToCanvases.bind(window.Converter);
                    window.__retryCalls = 0;
                    window.Converter.fileToCanvases = async function (file, dpi) {
                        window.__retryCalls += 1;
                        if (window.__retryCalls === 1) {
                            throw new Error('injected transient failure');
                        }
                        return original(file, dpi);
                    };
                }"""
            )
            page.check("#autoRetryFailed")
            page.click("#runBtn")
            page.wait_for_selector("#resultList a.js-dl-pdf", timeout=90000)
            page.wait_for_function("() => window.__retryCalls >= 2", timeout=30000)
            page.wait_for_function("() => document.querySelectorAll('#resultList .result-fail').length === 0", timeout=10000)
            assert page.locator("#resultList .result-row").count() == 1
            assert page.locator("#resultList a.js-dl-pdf").count() == 1
            assert page.text_content("#statusText").startswith("完成，成功 1 个")

            # Scheme 4: deterministic local notification spy.
            page.click("#clearBtn")
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 0", timeout=10000)
            page.set_input_files("#fileInput", [str(notify_file)])
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 1", timeout=30000)
            page.evaluate(
                """() => {
                    window.__notifyCalls = [];
                    window.Notification = class FakeNotification {
                        constructor(title, options) {
                            this.title = title;
                            this.body = options && options.body;
                            window.__notifyCalls.push({ title, body: this.body });
                        }
                        static get permission() { return 'granted'; }
                        static requestPermission() { return Promise.resolve('granted'); }
                        close() {}
                    };
                }"""
            )
            page.uncheck("#autoRetryFailed")
            page.check("#completionNotify")
            page.click("#runBtn")
            page.wait_for_selector("#resultList a.js-dl-pdf", timeout=90000)
            page.wait_for_function("() => window.__notifyCalls.length === 1", timeout=15000)
            notify_call = page.evaluate("() => window.__notifyCalls[0]")
            assert notify_call["title"] == "水印处理完成"
            assert "成功 1 个" in notify_call["body"], notify_call

            # Scheme 1: manifest.json in the all-results ZIP.
            page.wait_for_selector("#zipBtn[href]", timeout=30000)
            with page.expect_download(timeout=30000) as download_info:
                page.click("#zipBtn")
            with zipfile.ZipFile(download_info.value.path()) as zf:
                zip_names = set(zf.namelist())
                assert "manifest.json" in zip_names, zip_names
                manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
                pdf_entries = [name for name in zip_names if name.endswith(".pdf")]
                assert len(pdf_entries) == 1, zip_names
            assert manifest["appVersion"] == "v1.15.0"
            assert manifest["schema"] == 1
            assert manifest["entryCount"] == 1
            assert manifest["entries"][0]["output"] == pdf_entries[0]
            assert manifest["entries"][0]["source"] == "notify.png"
            assert manifest["entries"][0]["status"] == "ok"
            assert manifest["entries"][0]["bytes"] > 0

            # Selected ZIP also carries a manifest.
            page.check("#resultList .result-select")
            page.wait_for_selector("#zipSelectedBtn[href]", timeout=30000)
            with page.expect_download(timeout=30000) as selected_download_info:
                page.click("#zipSelectedBtn")
            with zipfile.ZipFile(selected_download_info.value.path()) as zf:
                selected_names = set(zf.namelist())
                assert "manifest.json" in selected_names, selected_names
                selected_manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            assert selected_manifest["entryCount"] == 1
            assert selected_manifest["entries"][0]["source"] == "notify.png"

            context.close()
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
