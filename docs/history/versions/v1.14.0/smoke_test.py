#!/usr/bin/env python3
"""v1.14.0 Playwright smoke test.

Covers the five selected schemes:
1. Local run-history statistics dashboard
2. Batch progress ETA / processing rate
3. Flat ZIP directory option
4. File queue drag-and-drop sorting
5. Input queue checkboxes and process-selected-only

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

PROJECT = Path("/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版")
HTML = PROJECT / "pdf-watermark-tool.html"
CHROMIUM = "/usr/local/bin/chromium"
HISTORY_KEY = "wb-image-pdf-run-history-v1"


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
        make_png(alpha)
        make_png(zeta)
        alpha_b64 = base64.b64encode(alpha.read_bytes()).decode("ascii")

        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=CHROMIUM,
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )

            # Scheme 1: history statistics dashboard in a fresh local-storage context.
            history_context = browser.new_context(viewport={"width": 1366, "height": 960})
            history_context.add_init_script(
                f"""(function() {{
                    const now = Date.now();
                    const rows = [
                        {{id:'h1', startedAt:now-60000, finishedAt:now-30000, version:'v1.14.0', trigger:'generate', total:3, ok:2, failed:1, skipped:0, cancelled:false, bytes:12345, durationMs:30000, zipName:''}},
                        {{id:'h2', startedAt:now-20000, finishedAt:now-10000, version:'v1.14.0', trigger:'retry', total:1, ok:1, failed:0, skipped:0, cancelled:false, bytes:6789, durationMs:10000, zipName:''}}
                    ];
                    localStorage.setItem({json.dumps(HISTORY_KEY)}, JSON.stringify(rows));
                }})();"""
            )
            hpage = history_context.new_page()
            hpage.on("pageerror", lambda exc: errors.append(f"history pageerror: {exc}"))
            hpage.goto(HTML.as_uri(), wait_until="load", timeout=60000)
            hpage.wait_for_function("() => !!window.AppI18nRefresh", timeout=10000)
            hpage.click("#historyBtn")
            hpage.wait_for_selector("#historyStats:not(:empty)", timeout=10000)
            assert hpage.locator("#historyStats .history-stat").count() == 9
            history_text = hpage.text_content("#historyStats")
            assert "运行 2 次" in history_text
            assert "成功 3/4（75%）" in history_text
            assert "失败 1 个" in history_text
            assert "总耗时 40.0 s" in history_text
            history_context.close()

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

            assert page.text_content("#appVersion") == "v1.14.0"
            for selector in [
                "#selectAllFiles", "#zipFlatDir", "#progressEta", "#historyStats",
                "#fileList", "#historyBtn", "#zipBtn", "#zipSelectedBtn",
            ]:
                assert page.locator(selector).count() == 1, selector

            page.select_option("#langSelect", "en")
            assert page.text_content("#zipFlatDir + span") == "Flatten ZIP directories (do not keep subfolders)"
            assert page.text_content("#selectAllFiles + span") == "Select all"
            page.select_option("#langSelect", "zh")
            assert page.text_content("#zipFlatDir + span") == "ZIP 内扁平化目录（不保留子目录）"

            # Scheme 2: ETA appears while a delayed batch is running.
            page.set_input_files("#fileInput", [str(alpha), str(zeta)])
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 2", timeout=30000)
            page.evaluate(
                """() => {
                    const original = window.Converter.fileToCanvases.bind(window.Converter);
                    window.Converter.fileToCanvases = async function (file, dpi) {
                        await new Promise((resolve) => setTimeout(resolve, 450));
                        return original(file, dpi);
                    };
                }"""
            )
            page.click("#runBtn")
            page.wait_for_function(
                "() => (document.querySelector('#progressEta').textContent || '').includes('预计剩余')",
                timeout=15000,
            )
            page.wait_for_selector("#resultList a.js-dl-pdf", timeout=90000)
            page.wait_for_function("() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 2", timeout=30000)
            assert page.text_content("#progressEta") == ""

            # Scheme 3: flat ZIP entries for same basename in different virtual folders.
            page.click("#clearBtn")
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 0", timeout=10000)
            page.evaluate(
                """([b64]) => {
                    const binary = atob(b64);
                    const bytes = new Uint8Array(binary.length);
                    for (let i = 0; i < binary.length; i += 1) bytes[i] = binary.charCodeAt(i);
                    function makeFile(name, relPath) {
                        const file = new File([bytes], name, { type: 'image/png' });
                        Object.defineProperty(file, '_relPath', { value: relPath, writable: true, configurable: true });
                        return file;
                    }
                    const dt = new DataTransfer();
                    dt.items.add(makeFile('alpha.png', 'sub1/alpha.png'));
                    dt.items.add(makeFile('alpha.png', 'sub2/alpha.png'));
                    const input = document.querySelector('#fileInput');
                    input.files = dt.files;
                    input.dispatchEvent(new Event('change', { bubbles: true }));
                }""",
                [alpha_b64],
            )
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 2", timeout=30000)
            assert "sub1/alpha.png" in page.text_content("#fileList")
            assert "sub2/alpha.png" in page.text_content("#fileList")
            page.check("#zipFlatDir")
            page.click("#runBtn")
            page.wait_for_selector("#zipBtn[href]", timeout=90000)
            with page.expect_download(timeout=30000) as download_info:
                page.click("#zipBtn")
            download = download_info.value
            with zipfile.ZipFile(download.path()) as zf:
                names = set(zf.namelist())
            assert len(names) == 2, names
            assert all("/" not in name for name in names), names
            assert "alpha.png.pdf" in names, names
            assert any(name.startswith("alpha.png(") and name.endswith(".pdf") for name in names), names
            page.reload(wait_until="load", timeout=60000)
            page.wait_for_function("() => !!window.AppI18nRefresh", timeout=10000)
            assert page.is_checked("#zipFlatDir")

            # Scheme 4: drag-and-drop queue sorting. File objects are not persisted across reload.
            page.set_input_files("#fileInput", [str(alpha), str(zeta)])
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 2", timeout=30000)
            assert file_order(page) == ["alpha.png", "zeta.png"]
            try:
                page.locator("#fileList .file-item").first.drag_to(
                    page.locator("#fileList .file-item").nth(1), timeout=5000
                )
                page.wait_for_timeout(300)
            except Exception:
                pass
            if file_order(page) != ["zeta.png", "alpha.png"]:
                page.evaluate(
                    """() => {
                        const items = Array.from(document.querySelectorAll('#fileList .file-item'));
                        const dt = new DataTransfer();
                        const first = items[0];
                        const second = items[1];
                        first.dispatchEvent(new DragEvent('dragstart', { bubbles: true, dataTransfer: dt }));
                        second.dispatchEvent(new DragEvent('dragover', { bubbles: true, cancelable: true, dataTransfer: dt }));
                        second.dispatchEvent(new DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer: dt }));
                        first.dispatchEvent(new DragEvent('dragend', { bubbles: true, dataTransfer: dt }));
                    }"""
                )
                page.wait_for_function(
                    "() => Array.from(document.querySelectorAll('#fileList .file-name')).map(n => n.textContent.trim())[0] === 'zeta.png'",
                    timeout=10000,
                )
            assert file_order(page) == ["zeta.png", "alpha.png"]

            # Select-all checkbox acts on visible queue rows.
            page.check("#selectAllFiles")
            page.wait_for_function(
                "() => document.querySelectorAll('#fileList .file-select:checked').length === 2",
                timeout=10000,
            )
            page.uncheck("#selectAllFiles")
            page.wait_for_function(
                "() => document.querySelectorAll('#fileList .file-select:checked').length === 0",
                timeout=10000,
            )

            # Scheme 5: only the checked file is processed.
            page.check("#fileList .file-item:nth-child(1) .file-select")
            page.wait_for_function("() => document.querySelector('#selectAllFiles').indeterminate === true", timeout=10000)
            page.click("#runBtn")
            page.wait_for_selector("#resultList a.js-dl-pdf", timeout=90000)
            page.wait_for_function("() => document.querySelectorAll('#resultList .result-row').length === 1", timeout=30000)
            assert "zeta.png" in page.text_content("#resultList .result-name")
            assert page.locator("#resultList a.js-dl-pdf").count() == 1

            # Selected ZIP uses the same flat-entry helper.
            page.check("#resultList .result-select")
            page.wait_for_selector("#zipSelectedBtn[href]", timeout=30000)
            with page.expect_download(timeout=30000) as selected_download_info:
                page.click("#zipSelectedBtn")
            selected_download = selected_download_info.value
            with zipfile.ZipFile(selected_download.path()) as zf:
                selected_names = set(zf.namelist())
            assert len(selected_names) == 1, selected_names
            assert all("/" not in name for name in selected_names), selected_names
            assert next(iter(selected_names)).endswith(".pdf")

            context.close()

            # Mobile layout: new toolbar and history controls do not cause horizontal overflow.
            mobile = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            mpage = mobile.new_page()
            mpage.on("pageerror", lambda exc: errors.append(f"mobile pageerror: {exc}"))
            mpage.goto(HTML.as_uri(), wait_until="load", timeout=60000)
            mpage.wait_for_selector("#runBtn", timeout=10000)
            mpage.set_input_files("#fileInput", [str(alpha)])
            mpage.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 1", timeout=30000)
            assert mpage.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
            mpage.click("#historyBtn")
            mpage.wait_for_selector("#historyPanel:not([hidden])", timeout=10000)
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
