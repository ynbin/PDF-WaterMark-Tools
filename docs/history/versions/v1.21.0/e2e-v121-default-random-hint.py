#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.21.0 专项 E2E：默认加密方式 = random（每文件随机权限密码）+ 生成后导出强提示。

覆盖：
1. 首次加载默认选中第 4 项 random；#randomPwField 可见；none 未选中；版本号 v1.21.0。
2. 不手动切换模式直接生成：产物为 random 加密 PDF（空 user 密码 decrypt('')==1）；
   生成过程不自动下载任何文件（强提示而非自动导出，符合 Q2 选择）。
3. 生成完成后 #randomExportHint 可见，文案含数量与「导出」引导；#exportRandomPwBtn 可见且已启用（blob href）。
4. 点击导出按钮下载 CSV，表头含「所有者权限密码」「SHA-256指纹」，导出管线未被破坏。
5. 切到 none 后加密输入区 #randomPwField 隐藏。
6. 无 pageerror、无外部请求。

安全：真实随机 owner 密码不打印、不写入日志；CSV 落 /tmp 临时目录且不归档。
"""
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

HTML = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
OUT = Path('/tmp/v121-build/e2e-default')
OUT.mkdir(parents=True, exist_ok=True)

results = []


def record(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def make_sample(path):
    c = canvas.Canvas(str(path), pagesize=A4)
    c.drawString(72, 760, 'v1.21 default random sample')
    c.drawString(72, 740, 'per-file random owner password default')
    c.drawString(72, 720, '0123456789 !@#$%^&* -_=+?')
    c.showPage()
    c.save()


def download_first(page, selector, path, timeout=240000):
    loc = page.locator(selector).first
    with page.expect_download(timeout=timeout) as info:
        loc.click()
    dl = info.value
    dl.save_as(str(path))
    return path


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/local/bin/chromium', headless=True,
                                args=['--no-sandbox', '--disable-dev-shm-usage'])
    ctx = browser.new_context(accept_downloads=True)
    page = ctx.new_page()
    errors, requests, downloads = [], [], []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('request', lambda req: requests.append(req.url))
    page.on('download', lambda dl: downloads.append(dl.suggested_filename))

    sample = OUT / 'sample.pdf'
    make_sample(sample)

    try:
        page.goto(HTML.as_uri(), wait_until='load', timeout=60000)
        page.wait_for_function(
            '() => !!window.Converter && !!window.PDFEncrypt && !!window.I18n', timeout=30000)

        # ---- T1 首次加载默认 random ----
        mode = page.input_value('#pdfSecurityMode')
        record('T1-default-mode-random', mode == 'random', f'mode={mode}')
        page.wait_for_selector('#randomPwField:not([hidden])', timeout=10000)
        record('T1-random-field-visible', page.is_visible('#randomPwField'))
        none_sel = page.locator('#pdfSecurityMode option[value=none]').evaluate('el => el.selected')
        random_sel = page.locator('#pdfSecurityMode option[value=random]').evaluate('el => el.selected')
        record('T1-none-option-not-selected', none_sel is False, f'none.selected={none_sel}')
        record('T1-random-option-selected', random_sel is True, f'random.selected={random_sel}')
        ver = (page.text_content('#appVersion') or '').strip()
        record('T1-version-v121', ver == 'v1.21.0', f'version={ver}')

        # ---- T2 不切模式直接生成（默认 random），且不自动下载 ----
        page.set_input_files('#fileInput', [str(sample)])
        page.wait_for_function(
            "() => document.querySelectorAll('#fileList .file-row, #fileList li').length >= 1", timeout=15000)
        page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)
        page.click('#runBtn')
        page.wait_for_function(
            "() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 1", timeout=240000)
        record('T2-no-auto-download-on-generate', downloads == [], f'downloads={downloads}')

        pdf_path = download_first(page, '#resultList a.js-dl-pdf', OUT / 'default-random.pdf')
        reader = PdfReader(str(pdf_path))
        record('T2-default-random-pdf-encrypted', reader.is_encrypted is True)
        code = reader.decrypt('')
        record('T2-default-random-empty-user-code1', code == 1, f'decrypt(empty)={code}')

        # ---- T3 完成后强提示 + 导出按钮启用 ----
        page.wait_for_selector('#randomExportHint:not([hidden])', timeout=10000)
        hint = page.text_content('#randomExportHint') or ''
        record('T3-hint-visible-with-count-and-export',
               ('导出' in hint and '1' in hint), hint.strip()[:90])
        record('T3-export-btn-visible', page.is_visible('#exportRandomPwBtn'))
        page.wait_for_function(
            "() => { const b=document.getElementById('exportRandomPwBtn'); "
            "return b && !b.hidden && (b.getAttribute('href')||'').indexOf('blob:')===0 "
            "&& b.getAttribute('aria-disabled')!=='true'; }", timeout=10000)
        href = page.get_attribute('#exportRandomPwBtn', 'href') or ''
        record('T3-export-btn-enabled-blob', href.startswith('blob:'), f'href={href[:24]}')

        # ---- T4 点击导出 CSV ----
        csv_path = download_first(page, '#exportRandomPwBtn', OUT / 'random-passwords.csv')
        csv_text = csv_path.read_text(encoding='utf-8-sig')
        record('T4-csv-has-owner-pw-column', '所有者权限密码' in csv_text)
        record('T4-csv-has-sha-column', 'SHA-256指纹' in csv_text)
        csv_lines = [ln for ln in csv_text.splitlines() if ln.strip()]
        record('T4-csv-has-header-plus-one-row', len(csv_lines) == 2, f'lines={len(csv_lines)}')

        # ---- T5 切 none：random 输入区隐藏 ----
        page.select_option('#pdfSecurityMode', 'none')
        page.wait_for_selector('#randomPwField', state='hidden', timeout=10000)
        record('T5-switch-none-hides-random-field', True)

        # ---- T6 无外链 / 无 pageerror ----
        ext = [u for u in requests if u.startswith('http://') or u.startswith('https://')]
        record('T6-no-external-request', not ext, f'ext={ext[:3]}')
        record('T6-no-pageerror', not errors, str(errors[:2]))

    except Exception as e:
        record('EXCEPTION', False, repr(e))
    finally:
        ctx.close()
        browser.close()

passed = sum(1 for r in results if r['ok'])
total = len(results)
print('=' * 60)
print(f'V121_SUMMARY {passed}/{total}')
raise SystemExit(0 if passed == total else 1)
