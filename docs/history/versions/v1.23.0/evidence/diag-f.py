#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断 F 体检去重：复现上传->体检，轮询打印体检面板/列表/按钮状态与 console。"""
from pathlib import Path
from playwright.sync_api import sync_playwright
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
import shutil, time

HTML = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
OUT = Path('/tmp/v123-build/e2e-v123'); OUT.mkdir(parents=True, exist_ok=True)
dup_src = OUT/'dup-src.pdf'; dup_a = OUT/'dup-a.pdf'; dup_b = OUT/'dup-b.pdf'; other = OUT/'other.pdf'
if not dup_a.exists():
    c=canvas.Canvas(str(dup_src),pagesize=A4); c.drawString(72,760,'dup'); c.save()
    shutil.copyfile(dup_src,dup_a); shutil.copyfile(dup_src,dup_b)
    c=canvas.Canvas(str(other),pagesize=A4); c.drawString(72,760,'other'); c.save()

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/local/bin/chromium', headless=True, args=['--no-sandbox','--disable-dev-shm-usage'])
    pg = b.new_context(accept_downloads=True).new_page()
    pg.on('console', lambda m: print(f"[console.{m.type}] {m.text[:300]}"))
    pg.on('pageerror', lambda e: print(f"[pageerror] {str(e)[:300]}"))
    pg.goto(HTML.as_uri(), wait_until='load', timeout=60000)
    pg.wait_for_function("() => !!window.Converter && !!window.I18n", timeout=30000)
    pg.set_input_files('#fileInput', [str(dup_a), str(dup_b), str(other)])
    pg.wait_for_selector('#fileList .file-item', timeout=15000)
    pg.select_option('#pdfSecurityMode','none')
    pg.wait_for_selector('#runBtn:not([disabled])', timeout=30000)
    print("files:", pg.eval_on_selector_all('#fileList .file-item','e=>e.length'))
    print("queueHealth hidden before:", pg.get_attribute('#queueHealth','hidden'))
    pg.click('#queueInspectBtn')
    for i in range(14):
        pg.wait_for_timeout(1000)
        st = pg.evaluate("""() => {
          const qh=document.getElementById('queueHealth');
          const list=document.getElementById('queueHealthList');
          const btn=document.getElementById('queueDedupeBtn');
          const sum=document.getElementById('queueHealthSummary');
          const ib=document.getElementById('queueInspectBtn');
          return {
            qhHidden: qh ? qh.hidden : 'no-el',
            inspectDisabled: ib ? ib.disabled : 'no-el',
            summary: sum ? sum.textContent.trim().slice(0,160) : '',
            listChildren: list ? list.children.length : -1,
            listText: list ? list.textContent.trim().slice(0,400) : '',
            dedupeBtn: !!btn,
            dedupeVisible: btn ? !!(btn.offsetParent || btn.getClientRects().length) : false
          };
        }""")
        print(f"t+{i+1}s:", st)
        if st['dedupeBtn']:
            break
    pg.screenshot(path='/tmp/v123-build/f-diag.png', full_page=True)
    b.close()
