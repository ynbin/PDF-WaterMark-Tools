#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.18.0 专项 E2E：手机端加密加固。

覆盖：
- open-password 模式：AES-256/V5/R6/256；空/错误密码拒绝、user 密码可开；
  独立随机 owner（/O != /U）；user 密码下标准权限位 print 允许、modify/extract/annotate/assembly 拒绝。
- random 模式：同样只读权限 + 独立 owner；密码清单 CSV 无 owner 列；localStorage 无 user 密码。
- permissions 高级模式回归：显式勾选 modify/copy/print 后 /P 对应位置 1（v1.16 能力不破坏）。
- UI：手机兼容提示可见、security.note 含“所有者”说明；零外部请求、无 pageerror。
测试用固定假密码仅为夹具，不写入任何归档报告；脚本输出不打印真实随机密码。
"""
import csv
import io
import re
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader
import pikepdf
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

HTML = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
OUT = Path('/tmp/v118-build/e2e-security')
OUT.mkdir(parents=True, exist_ok=True)

results = []
PW_RE = re.compile(r'^[A-Za-z0-9!@#$%^&*\-_=+?]{16,18}$')


def record(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def make_sample(path, line):
    c = canvas.Canvas(str(path), pagesize=A4)
    c.drawString(72, 760, 'v1.18 security E2E sample')
    c.drawString(72, 740, line)
    c.drawString(72, 720, '0123456789 !@#$%^&* -_=+?')
    c.showPage()
    c.save()


def new_page(browser):
    ctx = browser.new_context(accept_downloads=True)
    page = ctx.new_page()
    errors, requests = [], []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('request', lambda req: requests.append(req.url))
    page.goto(HTML.as_uri(), wait_until='load', timeout=60000)
    page.wait_for_function('() => !!window.Converter && !!window.PDFEncrypt && !!window.I18n', timeout=30000)
    return ctx, page, errors, requests


def download_first(page, selector, path, timeout=240000):
    loc = page.locator(selector).first
    with page.expect_download(timeout=timeout) as info:
        loc.click()
    dl = info.value
    dl.save_as(str(path))
    return path


def read_detail_password(page, n=0):
    page.locator('#resultList .js-result-detail').nth(n).click()
    page.wait_for_selector('#resultDetailModal:not([hidden])', timeout=10000)
    masked = page.text_content('#detailRandomPwText') or ''
    assert '•' in masked, f'expected masked password, got {masked!r}'
    page.click('#detailRandomPwToggle')
    page.wait_for_function(
        "() => (document.getElementById('detailRandomPwText').textContent||'').indexOf('•')===-1",
        timeout=5000)
    pw = (page.text_content('#detailRandomPwText') or '').strip()
    page.click('#resultDetailClose')
    page.wait_for_function("() => document.getElementById('resultDetailModal').hidden === true", timeout=10000)
    return pw


def audit_readonly(path, user_pw, label):
    reader = PdfReader(str(path))
    record(f'{label}-encrypted', reader.is_encrypted is True)
    record(f'{label}-empty-pw-rejected', PdfReader(str(path)).decrypt('') == 0)
    record(f'{label}-wrong-pw-rejected', PdfReader(str(path)).decrypt('WrongPass-99') == 0)
    code = reader.decrypt(user_pw)
    record(f'{label}-user-pw-ok', code in (1, 2), f'code={code}')
    with pikepdf.open(str(path), password=user_pw) as pdf:
        enc = pdf.trailer['/Encrypt']
        record(f'{label}-aes256-v5r6',
               str(enc.get('/V')) == '5' and str(enc.get('/R')) == '6' and str(enc.get('/Length')) == '256',
               f"V={enc.get('/V')} R={enc.get('/R')} L={enc.get('/Length')}")
        o = bytes(enc.get('/O'))
        u = bytes(enc.get('/U'))
        record(f'{label}-owner-neq-user', o != u, f'O={len(o)}B U={len(u)}B')
        a = pdf.allow
        record(f'{label}-allow-print', a.print_lowres is True, f'print_lowres={a.print_lowres}')
        record(f'{label}-deny-modify', a.modify_other is False, f'modify_other={a.modify_other}')
        record(f'{label}-deny-extract', a.extract is False, f'extract={a.extract}')
        record(f'{label}-deny-annotate', a.modify_annotation is False, f'modify_annotation={a.modify_annotation}')
        record(f'{label}-deny-assemble', a.modify_assembly is False, f'modify_assembly={a.modify_assembly}')


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/local/bin/chromium', headless=True,
                                args=['--no-sandbox', '--disable-dev-shm-usage'])
    sample = OUT / 'sample.pdf'
    make_sample(sample, 'security sample alpha')

    # ---------- Case A：open-password 只读加固 ----------
    ctx, page, errors, requests = new_page(browser)
    try:
        page.set_input_files('#fileInput', [str(sample)])
        page.wait_for_function(
            "() => document.querySelectorAll('#fileList .file-row, #fileList li').length >= 1", timeout=15000)
        page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)
        page.select_option('#pdfSecurityMode', 'open-password')
        page.wait_for_selector('#openPwField:not([hidden])', timeout=10000)
        page.fill('#pdfOpenPassword', 'TestOpenPw-2026')
        page.fill('#pdfOpenPasswordConfirm', 'TestOpenPw-2026')
        page.wait_for_selector('#runBtn:not([disabled])', timeout=10000)
        record('open-mobile-hint-visible', page.is_visible('#securityMobileHint'))
        note = page.text_content('.security-note') or ''
        record('open-note-mentions-owner', '所有者' in note)
        page.click('#runBtn')
        page.wait_for_function(
            "() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 1", timeout=240000)
        pdf = download_first(page, '#resultList a.js-dl-pdf', OUT / 'open.pdf')
        audit_readonly(pdf, 'TestOpenPw-2026', 'open')
        record('open-no-pageerror', not errors, str(errors[:2]))
        record('open-no-external-request',
               not [u for u in requests if u.startswith('http://') or u.startswith('https://')], '')
    except Exception as e:
        record('open-case-exception', False, repr(e))
        try:
            print('STATUS:', page.text_content('#statusText') or '')
        except Exception:
            pass
    finally:
        ctx.close()

    # ---------- Case B：random 只读加固 + CSV 无 owner ----------
    ctx, page, errors, requests = new_page(browser)
    try:
        page.set_input_files('#fileInput', [str(sample)])
        page.wait_for_function(
            "() => document.querySelectorAll('#fileList .file-row, #fileList li').length >= 1", timeout=15000)
        page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)
        page.select_option('#pdfSecurityMode', 'random')
        page.wait_for_selector('#randomPwField:not([hidden])', timeout=10000)
        page.click('#runBtn')
        page.wait_for_function(
            "() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 1", timeout=240000)
        pdf = download_first(page, '#resultList a.js-dl-pdf', OUT / 'random.pdf')
        pw = read_detail_password(page, 0)
        record('random-pw-format', bool(PW_RE.match(pw)), f'len={len(pw)}')
        audit_readonly(pdf, pw, 'random')
        csv_path = download_first(page, '#exportRandomPwBtn', OUT / 'pw-list.csv')
        rows = list(csv.reader(io.StringIO(csv_path.read_text(encoding='utf-8-sig'))))
        header = rows[0] if rows else []
        record('random-csv-no-owner-column',
               not any(('owner' in h.lower() or '所有者' in h) for h in header), str(header))
        ls = page.evaluate("() => JSON.stringify(window.localStorage)")
        record('random-localstorage-no-pw', pw not in ls)
        record('random-no-pageerror', not errors, str(errors[:2]))
        record('random-no-external-request',
               not [u for u in requests if u.startswith('http://') or u.startswith('https://')], '')
    except Exception as e:
        record('random-case-exception', False, repr(e))
        try:
            print('STATUS:', page.text_content('#statusText') or '')
        except Exception:
            pass
    finally:
        ctx.close()

    # ---------- Case C：permissions 高级模式显式权限回归 ----------
    ctx, page, errors, requests = new_page(browser)
    try:
        page.set_input_files('#fileInput', [str(sample)])
        page.wait_for_function(
            "() => document.querySelectorAll('#fileList .file-row, #fileList li').length >= 1", timeout=15000)
        page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)
        page.select_option('#pdfSecurityMode', 'permissions')
        page.wait_for_selector('#ownerPwField:not([hidden])', timeout=10000)
        page.fill('#pdfOwnerPassword', 'OwnerTest-2026')
        page.fill('#pdfOwnerPasswordConfirm', 'OwnerTest-2026')
        perm_ui = page.evaluate(
            "() => { const f=document.getElementById('permOptionsField');"
            " const c=document.getElementById('permAllowModifying');"
            " const r=c?c.getBoundingClientRect():null;"
            " return { fieldHidden: f ? f.hidden : null,"
            " display: c ? getComputedStyle(c).display : null,"
            " box: r ? (Math.round(r.width)+'x'+Math.round(r.height)) : null }; }")
        record('perm-options-field-visible', perm_ui.get('fieldHidden') is False, str(perm_ui))
        # 自定义 checkbox 控件：用 JS 置位并派发 change，稳定覆盖 collectSecuritySettings 的 checked 读取路径
        page.evaluate(
            "() => { ['permAllowModifying','permAllowCopying'].forEach(function (id) {"
            " var el=document.getElementById(id);"
            " if (el && !el.checked) { el.checked=true; el.dispatchEvent(new Event('change',{bubbles:true})); } }); }")
        page.wait_for_selector('#runBtn:not([disabled])', timeout=10000)
        page.click('#runBtn')
        page.wait_for_function(
            "() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 1", timeout=240000)
        pdf = download_first(page, '#resultList a.js-dl-pdf', OUT / 'perm.pdf')
        with pikepdf.open(str(pdf), password='OwnerTest-2026') as pdfdoc:
            p = int(pdfdoc.trailer['/Encrypt']['/P']) & 0xFFFFFFFF
            record('perm-modify-bit-set', (p & 0x8) == 0x8, f'P={p:#010x}')
            record('perm-copy-bit-set', (p & 0x10) == 0x10, f'P={p:#010x}')
            record('perm-print-bit-set', (p & 0x4) == 0x4, f'P={p:#010x}')
        record('perm-wrong-owner-rejected',
               PdfReader(str(pdf)).decrypt('WrongOwner-99') == 0)
        record('perm-no-pageerror', not errors, str(errors[:2]))
    except Exception as e:
        record('perm-case-exception', False, repr(e))
        try:
            print('STATUS:', page.text_content('#statusText') or '')
        except Exception:
            pass
    finally:
        ctx.close()

    browser.close()

print('\n==== SUMMARY ====')
failed = [r for r in results if not r['ok']]
for r in results:
    print(('PASS' if r['ok'] else 'FAIL'), r['case'], '-', r['detail'])
print(f'total={len(results)} passed={len(results) - len(failed)} failed={len(failed)}')
raise SystemExit(1 if failed else 0)
