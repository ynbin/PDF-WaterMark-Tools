#!/usr/bin/env python3
"""v1.8.0 Playwright smoke test.

Covers the five selected schemes:
1. Config export/import
2. Result CSV report and output statistics
3. Custom watermark preset save/restore/select/delete
4. Keyboard shortcut and Esc viewer close
5. Paste-to-import files
"""
from pathlib import Path
import base64
import json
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
        png = td_path / "paste-smoke.png"
        make_png(png)
        png_b64 = base64.b64encode(png.read_bytes()).decode("ascii")

        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=CHROMIUM,
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )
            page = browser.new_page(viewport={"width": 1366, "height": 960})
            page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
            page.on(
                "console",
                lambda msg: errors.append(f"console.{msg.type}: {msg.text}")
                if msg.type == "error"
                else None,
            )

            page.goto(HTML.as_uri(), wait_until="load", timeout=60000)
            page.wait_for_selector("#wmPreset", timeout=10000)
            page.wait_for_function("() => !!window.AppI18nRefresh", timeout=10000)
            assert page.text_content("#appVersion") == "v1.8.0"

            # 3. Custom watermark preset: save, export, reload, select, delete.
            page.fill("#wmPresetName", "冒烟模板")
            page.fill("#wmText", "冒烟水印")
            page.click("#wmPresetSaveBtn")
            page.wait_for_function(
                "() => document.querySelectorAll('#wmPreset option[data-custom-preset]').length === 1",
                timeout=10000,
            )
            custom_value = page.eval_on_selector("#wmPreset", "el => el.value")
            assert custom_value.startswith("custom:"), custom_value

            with page.expect_download(timeout=30000) as download_info:
                page.click("#exportConfigBtn")
            config_download = download_info.value
            config_path = td_path / "exported-config.json"
            config_download.save_as(str(config_path))
            exported = json.loads(config_path.read_text(encoding="utf-8"))
            assert exported["app"] == "image-pdf-watermark-tool"
            assert exported["schema"] == 1
            assert len(exported["customWatermarkPresets"]) == 1
            assert exported["customWatermarkPresets"][0]["name"] == "冒烟模板"

            page.reload(wait_until="load", timeout=60000)
            page.wait_for_selector("#wmPreset", timeout=10000)
            page.wait_for_function(
                "() => document.querySelectorAll('#wmPreset option[data-custom-preset]').length === 1",
                timeout=10000,
            )
            assert page.eval_on_selector("#wmPreset", "el => el.value") == custom_value
            assert page.input_value("#wmText") == "冒烟水印"

            page.click("#wmPresetDeleteBtn")
            page.wait_for_function(
                "() => document.querySelectorAll('#wmPreset option[data-custom-preset]').length === 0",
                timeout=10000,
            )
            assert page.eval_on_selector("#wmPreset", "el => el.value") == "internal"
            assert page.input_value("#wmText") == "仅供内部使用"

            # 1. Config import: invalid file is rejected, valid file restores settings.
            invalid_config = td_path / "invalid-config.json"
            invalid_config.write_text("{not-json", encoding="utf-8")
            page.set_input_files("#configInput", str(invalid_config))
            page.wait_for_function(
                "() => document.querySelector('#configStatus').textContent.includes('无效')",
                timeout=10000,
            )

            valid_config = {
                "app": "image-pdf-watermark-tool",
                "schema": 1,
                "exportedAt": "2026-11-29T23:00:00.000Z",
                "language": "en",
                "dpi": "150",
                "watermark": {
                    "preset": "custom",
                    "settings": {
                        "text": "Imported Secret",
                        "fontSize": 4.2,
                        "spacing": 30,
                        "opacity": 0.2,
                        "angle": 35,
                        "color": "#123456",
                    },
                },
                "naming": {
                    "pdfTemplate": "{name}-imported.pdf",
                    "zipTemplate": "imported_{date}_{time}.zip",
                    "preset": "custom",
                },
                "customWatermarkPresets": [
                    {
                        "id": "imported-smoke",
                        "name": "导入模板",
                        "settings": {
                            "text": "导入模板水印",
                            "fontSize": 4.4,
                            "spacing": 28,
                            "opacity": 0.22,
                            "angle": 40,
                            "color": "#2F6B52",
                        },
                    }
                ],
            }
            valid_config_path = td_path / "valid-config.json"
            valid_config_path.write_text(json.dumps(valid_config, ensure_ascii=False), encoding="utf-8")
            page.set_input_files("#configInput", str(valid_config_path))
            page.wait_for_function(
                "() => document.querySelector('#configStatus').textContent.includes('imported')",
                timeout=10000,
            )
            assert page.input_value("#wmText") == "Imported Secret"
            assert page.input_value("#pdfNameTemplate") == "{name}-imported.pdf"
            assert page.input_value("#dpi") == "150"
            selected = page.select_option("#wmPreset", "custom:imported-smoke")
            assert selected == ["custom:imported-smoke"], selected
            assert page.input_value("#wmText") == "导入模板水印"
            page.select_option("#langSelect", "zh")

            # 5. Paste a file from clipboard.
            page.evaluate(
                """async (b64) => {
                    const binary = atob(b64);
                    const bytes = new Uint8Array(binary.length);
                    for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
                    const file = new File([bytes], 'paste-smoke.png', { type: 'image/png' });
                    const dataTransfer = new DataTransfer();
                    dataTransfer.items.add(file);
                    const event = new Event('paste', { bubbles: true, cancelable: true });
                    Object.defineProperty(event, 'clipboardData', { value: dataTransfer });
                    document.dispatchEvent(event);
                }""",
                png_b64,
            )
            page.wait_for_selector("#fileList .file-item", timeout=10000)
            page.wait_for_selector("#previewStage canvas", state="visible", timeout=60000)
            page.wait_for_function("() => !document.querySelector('#runBtn').disabled", timeout=30000)

            # 4. Ctrl/Cmd+Enter starts generation.
            page.keyboard.press("Control+Enter")
            page.wait_for_selector("#resultList a.js-dl-pdf", timeout=90000)
            page.wait_for_selector("#zipBtn[href]", timeout=30000)

            pdf_name = page.get_attribute("#resultList a.js-dl-pdf", "download")
            assert pdf_name == "paste-smoke-imported.pdf", pdf_name
            stats = page.text_content("#resultStats") or ""
            assert "总输出" in stats and "耗时" in stats, stats
            assert page.locator("#resultList .result-fail").count() == 0

            # 2. CSV report is generated and downloadable.
            page.wait_for_selector("#exportCsvBtn[href]", timeout=10000)
            with page.expect_download(timeout=30000) as csv_info:
                page.click("#exportCsvBtn")
            csv_path = td_path / "results.csv"
            csv_info.value.save_as(str(csv_path))
            csv_bytes = csv_path.read_bytes()
            assert csv_bytes.startswith(b"\xef\xbb\xbf"), csv_bytes[:8]
            csv_text = csv_bytes.decode("utf-8-sig")
            assert "原始相对路径" in csv_text
            assert "paste-smoke.png" in csv_text
            assert "paste-smoke-imported.pdf" in csv_text
            assert "成功" in csv_text

            # 4. Esc closes the image viewer.
            page.click("#resultList .js-save-img")
            page.wait_for_selector("#imgViewer:not([hidden])", timeout=30000)
            page.keyboard.press("Escape")
            page.wait_for_function(
                "() => document.querySelector('#imgViewer').hasAttribute('hidden')",
                timeout=10000,
            )

            browser.close()

    real_errors = [e for e in errors if "favicon" not in e.lower()]
    if real_errors:
        print(json.dumps({"ok": False, "errors": real_errors}, ensure_ascii=False, indent=2))
        return 1
    print("SMOKE_TEST_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
