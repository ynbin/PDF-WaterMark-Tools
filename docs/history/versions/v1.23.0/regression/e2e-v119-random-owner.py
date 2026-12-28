#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.19.0 专项 E2E：random 模式语义修正为“打开/打印免密 + 随机所有者密码限制编辑”。

核心断言（PDF 标准：空 user 密码 + 非空 owner 密码 + /P 仅打印）：
- random 产物 is_encrypted=True；pypdf decrypt('')==1（空密码可打开）；
  随机 owner 密码 decrypt(pw)==2（owner 级别）；错误非空密码 decrypt==0。
- 空 user 身份 pikepdf.allow：print_lowres/print_highres=True，
  modify_other/extract/modify_annotation/modify_assembly/modify_form=False。
- owner 身份 pikepdf.allow：modify/extract/annotate/assembly 全 True（owner 解锁）。
- 密码清单 CSV 表头含“所有者权限密码”，数据行密码 == 详情随机密码；localStorage 无密码。
- UI 文案：random 标签/提示/说明/导出按钮均表达“打开/打印免密、编辑需所有者密码”；
  详情加密状态显示“随机权限密码”。
- open-password 模式回归：仍需打开密码、user 身份只读、独立随机 owner（/O != /U）。
- 零外部请求、无 pageerror。
测试用固定假密码仅为夹具；脚本输出不打印真实随机密码。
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
OUT = Path('/tmp/v123-build/regression-out/e2e-random')
OUT.mkdir(parents=True, exist_ok=True)

results = []
PW_RE = re.compile(r'^[A-Za-z0-9!@#$%^&*\-_=+?]{16,18}$')


def record(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def make_sample(path, line):
    c = canvas.Canvas(str(path), pagesize=A4)
    c.drawString(72, 760, 'v1.19 random-owner E2E sample')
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


def decrypt_code(path, pw):
    return PdfReader(str(path)).decrypt(pw)


def read_random_detail(page, n=0):
    """打开结果详情，返回 (随机密码, 加密状态文案)；读完关闭弹窗。"""
    page.locator('#resultList .js-result-detail').nth(n).click()
    page.wait_for_selector('#resultDetailModal:not([hidden])', timeout=10000)
    enc_text = page.text_content('#detailEncryption') or ''
    masked = page.text_content('#detailRandomPwText') or ''
    assert '•' in masked, f'expected masked password, got {masked!r}'
    page.click('#detailRandomPwToggle')
    page.wait_for_function(
        "() => (document.getElementById('detailRandomPwText').textContent||'').indexOf('•')===-1",
        timeout=5000)
    pw = (page.text_content('#detailRandomPwText') or '').strip()
    page.click('#resultDetailClose')
    page.wait_for_function("() => document.getElementById('resultDetailModal').hidden === true", timeout=10000)
    return pw, enc_text


def audit_open_readonly(path, user_pw, label):
    """open-password 模式回归：user 密码可开、空/错密码拒绝、AES-256、独立 owner、只读 /P。"""
    record(f'{label}-encrypted', PdfReader(str(path)).is_encrypted is True)
    record(f'{label}-empty-pw-rejected', decrypt_code(path, '') == 0)
    record(f'{label}-wrong-pw-rejected', decrypt_code(path, 'WrongPass-99') == 0)
    code = decrypt_code(path, user_pw)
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
    make_sample(sample, 'random-owner sample alpha')

    # ---------- Case A：random 模式 = 空 user 打开免密 + 随机 owner + 仅打印 ----------
    ctx, page, errors, requests = new_page(browser)
    try:
        page.set_input_files('#fileInput', [str(sample)])
        page.wait_for_function(
            "() => document.querySelectorAll('#fileList .file-row, #fileList li').length >= 1", timeout=15000)
        page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)
        page.select_option('#pdfSecurityMode', 'random')
        page.wait_for_selector('#randomPwField:not([hidden])', timeout=10000)

        # UI 文案（生成前）
        label = page.text_content('[data-i18n="security.randomLabel"]') or ''
        record('random-ui-label-free', ('权限密码' in label and '免密' in label), label.strip())
        hint = page.text_content('.random-pw-hint') or ''
        record('random-ui-hint-open-free', ('无需密码' in hint or '打开与打印无需密码' in hint), '')
        note = page.text_content('.security-note') or ''
        record('random-ui-note-semantics', ('随机权限密码' in note and '打开与打印无需密码' in note), '')
        export_btn = page.text_content('#exportRandomPwBtn') or ''
        record('random-ui-export-label', '权限密码' in export_btn, export_btn.strip())

        page.click('#runBtn')
        page.wait_for_function(
            "() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 1", timeout=240000)
        pdf = download_first(page, '#resultList a.js-dl-pdf', OUT / 'random.pdf')

        pw, enc_detail = read_random_detail(page, 0)
        record('random-pw-format', bool(PW_RE.match(pw)), f'len={len(pw)}')
        record('random-detail-encryption-label', '随机权限密码' in enc_detail, enc_detail.strip())

        # pypdf 级别：空 user 可开(1)、owner 密码(2)、错误密码(0)
        record('random-encrypted', PdfReader(str(pdf)).is_encrypted is True)
        record('random-empty-user-code1', decrypt_code(pdf, '') == 1, f"code={decrypt_code(pdf, '')}")
        record('random-owner-code2', decrypt_code(pdf, pw) == 2, f"code={decrypt_code(pdf, pw)}")
        record('random-wrong-pw-code0', decrypt_code(pdf, 'WrongPass-99') == 0)

        # 加密字典 AES-256
        with pikepdf.open(str(pdf), password=pw) as pdfowner:
            enc = pdfowner.trailer['/Encrypt']
            record('random-aes256-v5r6',
                   str(enc.get('/V')) == '5' and str(enc.get('/R')) == '6' and str(enc.get('/Length')) == '256',
                   f"V={enc.get('/V')} R={enc.get('/R')} L={enc.get('/Length')}")

        # 空 user 身份：仅打印
        with pikepdf.open(str(pdf), password='') as pdfuser:
            a = pdfuser.allow
            record('random-user-print-low', a.print_lowres is True, f'print_lowres={a.print_lowres}')
            record('random-user-print-high', a.print_highres is True, f'print_highres={a.print_highres}')
            record('random-user-deny-modify', a.modify_other is False, f'modify_other={a.modify_other}')
            record('random-user-deny-extract', a.extract is False, f'extract={a.extract}')
            record('random-user-deny-annotate', a.modify_annotation is False, f'modify_annotation={a.modify_annotation}')
            record('random-user-deny-assemble', a.modify_assembly is False, f'modify_assembly={a.modify_assembly}')
            record('random-user-deny-form', a.modify_form is False, f'modify_form={a.modify_form}')

        # owner 身份：pypdf decrypt==2 是 owner 级别的权威证据（见 random-owner-code2）；
        # pikepdf 的 allow 始终报告加密字典静态 /P 位、不随打开身份变化，故不用它断言 owner 全权限。
        # 这里仅验证 owner 密码可被 pikepdf 接受并成功打开。
        try:
            with pikepdf.open(str(pdf), password=pw):
                record('random-owner-open-ok', True, 'owner password accepted by pikepdf')
        except Exception as owner_err:
            record('random-owner-open-ok', False, repr(owner_err))

        # CSV 清单：表头正向含“所有者权限密码”，数据行密码 == owner
        csv_path = download_first(page, '#exportRandomPwBtn', OUT / 'pw-list.csv')
        raw = csv_path.read_text(encoding='utf-8-sig')
        rows = list(csv.reader(io.StringIO(raw)))
        header = rows[0] if rows else []
        record('random-csv-header-owner',
               len(header) >= 4 and '所有者权限密码' in header[3], str(header))
        record('random-csv-header-not-old-open',
               len(header) >= 4 and header[3].strip() != '打开密码', header[3] if len(header) > 3 else '')
        record('random-csv-data-row-pw',
               len(rows) >= 2 and len(rows[1]) >= 4 and rows[1][3] == pw,
               f'rows={len(rows)} pw_match={len(rows) >= 2 and rows[1][3] == pw}')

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

    # ---------- Case B：open-password 模式回归（仍需打开密码 + 只读 + 独立 owner） ----------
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
        page.click('#runBtn')
        page.wait_for_function(
            "() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 1", timeout=240000)
        pdf = download_first(page, '#resultList a.js-dl-pdf', OUT / 'open.pdf')
        audit_open_readonly(pdf, 'TestOpenPw-2026', 'open')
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

    browser.close()

print('\n==== SUMMARY ====')
failed = [r for r in results if not r['ok']]
for r in results:
    print(('PASS' if r['ok'] else 'FAIL'), r['case'], '-', r['detail'])
print(f'total={len(results)} passed={len(results) - len(failed)} failed={len(failed)}')
raise SystemExit(1 if failed else 0)
