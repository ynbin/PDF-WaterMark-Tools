#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断 smoke cancel 段：复现导入->运行->停止，轮询状态时间线（不做断言）。
用法: python3 diag-cancel.py [html_path] [mode]
"""
import sys, tempfile, struct, zlib, time
from pathlib import Path
from playwright.sync_api import sync_playwright

HTML = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    '/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
MODE = sys.argv[2] if len(sys.argv) > 2 else 'none'


def make_png(path):
    w, h = 120, 80
    raw = b"".join(b"\x00" + b"\xff\xff\xff" * w for _ in range(h))
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + \
          chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
    path.write_bytes(png)


with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    pngs = []
    for n in ('alpha', 'zeta', 'dup'):
        p = td / f'{n}.png'; make_png(p); pngs.append(str(p))

    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/local/bin/chromium', headless=True,
                              args=['--no-sandbox', '--disable-dev-shm-usage'])
        ctx = b.new_context(viewport={"width": 1366, "height": 960})
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(HTML.as_uri(), wait_until='load', timeout=60000)
        pg.wait_for_selector('#runBtn', timeout=10000)
        pg.wait_for_function("() => !!window.AppI18nRefresh", timeout=10000)

        pg.set_input_files('#fileInput', pngs)
        pg.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 3", timeout=10000)
        pg.evaluate("""() => {
            const original = window.Converter.fileToCanvases.bind(window.Converter);
            window.Converter.fileToCanvases = async function (file, dpi) {
                await new Promise(r => setTimeout(r, 300));
                return original(file, dpi);
            };
        }""")
        pg.wait_for_function("() => !document.querySelector('#runBtn').disabled", timeout=30000)
        pg.select_option('#pdfSecurityMode', MODE)
        print(f'[diag] mode={MODE} html={HTML.name}')
        pg.click('#runBtn')
        pg.wait_for_selector('#cancelRunBtn:not([hidden])', timeout=10000)
        t0 = time.time()
        pg.click('#cancelRunBtn')
        last = ''
        for i in range(40):  # 20s
            time.sleep(0.5)
            st = pg.text_content('#statusText') or ''
            ch = pg.eval_on_selector('#cancelRunBtn', 'el => el.hidden')
            dis = pg.eval_on_selector('#cancelRunBtn', 'el => el.disabled')
            ctxt = pg.text_content('#cancelRunBtn') or ''
            rows = pg.locator('#resultList .result-row').count()
            links = pg.locator('#resultList a.js-dl-pdf').count()
            fails = pg.locator('#resultList .result-fail').count()
            line = f't={time.time()-t0:4.1f}s status={st.strip()!r} cancelHidden={ch} disabled={dis} btn={ctxt.strip()!r} rows={rows} links={links} fails={fails}'
            if line != last:
                print(line); last = line
            if '已停止' in st:
                print('[diag] REACHED_CANCELLED_STATUS')
                break
        print('[diag] pageerrors:', errs[:3])
        ctx.close(); b.close()
