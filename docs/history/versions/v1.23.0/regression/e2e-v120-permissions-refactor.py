#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.20.0 专项 E2E：加密选项收敛重构 + permissions 详情文案 + 权限位映射矩阵。

覆盖：
- permissions 模式（空 user 打开免密 + 用户 owner）三组勾选，直接读加密字典 /P 位：
  A1 仅打印（print+highPrint，其余清）；A2 全选（bit3-6/9-12 全置）；A3 全不勾（用户位全清）。
- pypdf 解密级别：空密码 decrypt('')==1、owner==2、错误密码==0；AES-256 V5/R6。
- 详情文案：permissions 显示“权限声明/打开免密”且不含“打开密码”；none 显示“未加密”。
- 重构等价：open-password 仍只读（由 v1.19 回归覆盖，本脚本不重复）；localStorage 不持久化 owner。
- 零外部请求、无 pageerror。
测试用固定假密码仅为夹具；脚本不打印真实随机密码（本版本 permissions owner 为固定夹具）。
"""
import re
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader
import pikepdf
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

HTML = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
OUT = Path('/tmp/v123-build/regression-out/e2e-perm')
OUT.mkdir(parents=True, exist_ok=True)

OWNER = 'OwnerTest-2026'
results = []


def record(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def make_sample(path, line):
    c = canvas.Canvas(str(path), pagesize=A4)
    c.drawString(72, 760, 'v1.20 permissions refactor sample')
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


def read_detail_enc(page, n=0):
    page.locator('#resultList .js-result-detail').nth(n).click()
    page.wait_for_selector('#resultDetailModal:not([hidden])', timeout=10000)
    enc = page.text_content('#detailEncryption') or ''
    page.click('#resultDetailClose')
    page.wait_for_function("() => document.getElementById('resultDetailModal').hidden === true", timeout=10000)
    return enc


def gen_permissions(page, sample, out_pdf, checks):
    page.set_input_files('#fileInput', [str(sample)])
    page.wait_for_function(
        "() => document.querySelectorAll('#fileList .file-row, #fileList li').length >= 1", timeout=15000)
    page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)
    page.select_option('#pdfSecurityMode', 'permissions')
    page.wait_for_selector('#ownerPwField:not([hidden])', timeout=10000)
    page.fill('#pdfOwnerPassword', OWNER)
    page.fill('#pdfOwnerPasswordConfirm', OWNER)
    for cid, on in checks.items():
        loc = page.locator('#' + cid)
        if on:
            loc.check()
        else:
            loc.uncheck()
    page.wait_for_selector('#runBtn:not([disabled])', timeout=10000)
    page.click('#runBtn')
    page.wait_for_function(
        "() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 1", timeout=240000)
    return download_first(page, '#resultList a.js-dl-pdf', out_pdf)


def audit_permissions_pdf(path, label, expect_set, expect_clear):
    record(f'{label}-encrypted', PdfReader(str(path)).is_encrypted is True)
    record(f'{label}-empty-user-code1', decrypt_code(path, '') == 1, f"code={decrypt_code(path, '')}")
    record(f'{label}-owner-code2', decrypt_code(path, OWNER) == 2, f"code={decrypt_code(path, OWNER)}")
    record(f'{label}-wrong-code0', decrypt_code(path, 'WrongPass-99') == 0)
    with pikepdf.open(str(path), password=OWNER) as pdf:
        enc = pdf.trailer['/Encrypt']
        record(f'{label}-aes256-v5r6',
               str(enc.get('/V')) == '5' and str(enc.get('/R')) == '6' and str(enc.get('/Length')) == '256',
               f"V={enc.get('/V')} R={enc.get('/R')} L={enc.get('/Length')}")
    with pikepdf.open(str(path), password='') as pdf:
        enc = pdf.trailer['/Encrypt']
        P = int(enc['/P']) & 0xFFFFFFFF
        record(f'{label}-P-reserved-bits', (P & 0xFFFFF0C0) == 0xFFFFF0C0, f'P=0x{P:08x}')
        record(f'{label}-P-expected-set', (P & expect_set) == expect_set,
               f'P=0x{P:08x} set=0x{expect_set:08x}')
        record(f'{label}-P-expected-clear', (P & expect_clear) == 0,
               f'P=0x{P:08x} clear=0x{expect_clear:08x}')
        a = pdf.allow
        record(f'{label}-allow-print', a.print_lowres is bool(expect_set & PRINT_BIT),
               f'print_lowres={a.print_lowres} expect={bool(expect_set & PRINT_BIT)}')


# PDF 权限位（整数 bit index = PDF 位号-1）：print=0x0004 modify=0x0008 copy=0x0010
# annotate=0x0020 fill=0x0100 extract=0x0200 assemble=0x0400 highPrint=0x0800
# 保留位：PDF bit7/8=0x00C0，PDF bit13-32=0xFFFFF000（库 buildPermissions 恒置 1）
PRINT_BIT = 0x0004
HIGH_PRINT_BIT = 0x0800
ALL_USER_BITS = 0x0F3C
PRINT_HIGH = PRINT_BIT | HIGH_PRINT_BIT  # 0x0804

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/local/bin/chromium', headless=True,
                                args=['--no-sandbox', '--disable-dev-shm-usage'])
    sample = OUT / 'sample.pdf'
    make_sample(sample, 'permissions matrix sample')

    # ---------- A1：仅打印 ----------
    ctx, page, errors, requests = new_page(browser)
    try:
        checks = {'permAllowPrinting': True, 'permAllowCopying': False, 'permAllowModifying': False,
                  'permAllowAnnotating': False, 'permAllowForms': False, 'permAllowAssembly': False}
        pdf = gen_permissions(page, sample, OUT / 'perm-print.pdf', checks)
        audit_permissions_pdf(pdf, 'A1-print-only', PRINT_HIGH, ALL_USER_BITS & ~PRINT_HIGH)
        enc = read_detail_enc(page, 0)
        record('A1-detail-permissions-label', ('权限声明' in enc and '打开密码' not in enc), enc.strip())
        ls = page.evaluate("() => JSON.stringify(window.localStorage)")
        record('A1-localstorage-no-owner', OWNER not in ls)
        record('A1-no-pageerror', not errors, str(errors[:2]))
        record('A1-no-external-request',
               not [u for u in requests if u.startswith('http://') or u.startswith('https://')], '')
    except Exception as e:
        record('A1-case-exception', False, repr(e))
    finally:
        ctx.close()

    # ---------- A2：全选 ----------
    ctx, page, errors, requests = new_page(browser)
    try:
        checks = {'permAllowPrinting': True, 'permAllowCopying': True, 'permAllowModifying': True,
                  'permAllowAnnotating': True, 'permAllowForms': True, 'permAllowAssembly': True}
        pdf = gen_permissions(page, sample, OUT / 'perm-all.pdf', checks)
        audit_permissions_pdf(pdf, 'A2-all', ALL_USER_BITS, 0)
        enc = read_detail_enc(page, 0)
        record('A2-detail-permissions-label', ('权限声明' in enc and '打开密码' not in enc), enc.strip())
        record('A2-no-pageerror', not errors, str(errors[:2]))
        record('A2-no-external-request',
               not [u for u in requests if u.startswith('http://') or u.startswith('https://')], '')
    except Exception as e:
        record('A2-case-exception', False, repr(e))
    finally:
        ctx.close()

    # ---------- A3：全不勾 ----------
    ctx, page, errors, requests = new_page(browser)
    try:
        checks = {'permAllowPrinting': False, 'permAllowCopying': False, 'permAllowModifying': False,
                  'permAllowAnnotating': False, 'permAllowForms': False, 'permAllowAssembly': False}
        pdf = gen_permissions(page, sample, OUT / 'perm-none.pdf', checks)
        audit_permissions_pdf(pdf, 'A3-no-perm', 0, ALL_USER_BITS)
        enc = read_detail_enc(page, 0)
        record('A3-detail-permissions-label', ('权限声明' in enc and '打开密码' not in enc), enc.strip())
        record('A3-no-pageerror', not errors, str(errors[:2]))
        record('A3-no-external-request',
               not [u for u in requests if u.startswith('http://') or u.startswith('https://')], '')
    except Exception as e:
        record('A3-case-exception', False, repr(e))
    finally:
        ctx.close()

    # ---------- B1：none 模式详情“未加密”（覆盖 encryptionStatusKey 的 plain 分支） ----------
    ctx, page, errors, requests = new_page(browser)
    try:
        page.set_input_files('#fileInput', [str(sample)])
        page.wait_for_function(
            "() => document.querySelectorAll('#fileList .file-row, #fileList li').length >= 1", timeout=15000)
        page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)
        page.select_option('#pdfSecurityMode', 'none')
        page.wait_for_selector('#runBtn:not([disabled])', timeout=10000)
        page.click('#runBtn')
        page.wait_for_function(
            "() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 1", timeout=240000)
        pdf = download_first(page, '#resultList a.js-dl-pdf', OUT / 'plain.pdf')
        record('B1-plain-not-encrypted', PdfReader(str(pdf)).is_encrypted is False)
        enc = read_detail_enc(page, 0)
        record('B1-detail-plain-label', '未加密' in enc, enc.strip())
        record('B1-no-pageerror', not errors, str(errors[:2]))
        record('B1-no-external-request',
               not [u for u in requests if u.startswith('http://') or u.startswith('https://')], '')
    except Exception as e:
        record('B1-case-exception', False, repr(e))
    finally:
        ctx.close()

    browser.close()

print('\n==== SUMMARY ====')
failed = [r for r in results if not r['ok']]
for r in results:
    print(('PASS' if r['ok'] else 'FAIL'), r['case'], '-', r['detail'])
print(f'total={len(results)} passed={len(results) - len(failed)} failed={len(failed)}')
raise SystemExit(1 if failed else 0)
