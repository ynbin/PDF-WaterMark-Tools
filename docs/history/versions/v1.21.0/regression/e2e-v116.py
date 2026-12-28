#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.16.0 端到端专项：默认回归 / AES-256 打开密码 / 权限声明 / 校验 / 指纹 / CSV / ZIP / 预览拦截。"""
import json
import zipfile
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader
import pikepdf

HTML = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
SAMPLE = Path('/tmp/pdf-encrypt-check/sample-text.pdf')
OUT = Path('/tmp/v119-build/regression-out/v116')
OUT.mkdir(parents=True, exist_ok=True)

results = []


def record(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def new_page(browser):
    context = browser.new_context(accept_downloads=True)
    page = context.new_page()
    errors = []
    requests = []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('request', lambda req: requests.append(req.url))
    page.goto(HTML.as_uri(), wait_until='load', timeout=60000)
    page.wait_for_function('() => !!window.Converter && !!window.PDFEncrypt && !!window.I18n', timeout=30000)
    return context, page, errors, requests


def upload_and_run(page, timeout=180000):
    page.set_input_files('#fileInput', str(SAMPLE))
    page.wait_for_function('() => document.querySelectorAll("#fileList .file-row, #fileList li").length > 0', timeout=15000)
    page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)
    page.select_option('#pdfSecurityMode', 'none')
    page.click('#runBtn')
    page.wait_for_selector('#resultList a.js-dl-pdf', timeout=timeout)


def download_first(page, selector, path, timeout=120000):
    with page.expect_download(timeout=timeout) as info:
        page.click(selector)
    download = info.value
    download.save_as(str(path))
    return path


def file_sha256(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def open_detail_sha(page):
    page.click('#resultList .js-result-detail')
    page.wait_for_selector('#resultDetailModal:not([hidden])', timeout=10000)
    sha = page.text_content('#detailSha256') or ''
    enc = page.text_content('#detailEncryption') or ''
    page.click('#resultDetailClose')
    page.wait_for_function("() => document.getElementById('resultDetailModal').hidden === true", timeout=10000)
    return sha.strip(), enc.strip()


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/local/bin/chromium', headless=True,
                                args=['--no-sandbox', '--disable-dev-shm-usage'])

    # ---------- Case 1: 默认不加密回归 + SHA-256 ----------
    ctx, page, errors, requests = new_page(browser)
    try:
        upload_and_run(page)
        pdf_path = download_first(page, '#resultList a.js-dl-pdf', OUT / 'none.pdf')
        sha = file_sha256(pdf_path)
        reader = PdfReader(str(pdf_path))
        record('default-not-encrypted', reader.is_encrypted is False, f'bytes={pdf_path.stat().st_size}')
        record('default-sha256-format', len(sha) == 64, sha[:16])
        detail_sha, detail_enc = open_detail_sha(page)
        record('default-detail-sha256-match', detail_sha == sha, f'detail={detail_sha[:16]}')
        record('default-detail-plain-label', '未加密' in detail_enc, detail_enc)
        csv_path = download_first(page, '#exportCsvBtn', OUT / 'none.csv')
        csv_text = csv_path.read_text(encoding='utf-8-sig')
        record('default-csv-has-sha-column', 'SHA-256指纹' in csv_text and sha in csv_text)
        record('default-csv-plain-label', '未加密' in csv_text)
        ext = [u for u in requests if u.startswith('http://') or u.startswith('https://')]
        record('default-no-external-request', not ext, f'ext={ext[:3]}')
        record('default-no-pageerror', not errors, str(errors[:2]))
    except Exception as e:
        record('default-case-exception', False, repr(e))
    finally:
        ctx.close()

    # ---------- Case 2: AES-256 打开密码 ----------
    ctx, page, errors, requests = new_page(browser)
    pw = 'Test@2026pw'
    try:
        page.set_input_files('#fileInput', str(SAMPLE))
        page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)
        page.select_option('#pdfSecurityMode', 'open-password')
        page.wait_for_selector('#openPwField:not([hidden])', timeout=10000)
        page.fill('#pdfOpenPassword', pw)
        page.fill('#pdfOpenPasswordConfirm', pw)
        page.wait_for_selector('#runBtn:not([disabled])', timeout=10000)
        page.click('#runBtn')
        page.wait_for_selector('#resultList a.js-dl-pdf', timeout=180000)
        pdf_path = download_first(page, '#resultList a.js-dl-pdf', OUT / 'open.pdf')
        sha = file_sha256(pdf_path)

        reader = PdfReader(str(pdf_path))
        record('open-is-encrypted', reader.is_encrypted is True)
        ok_pw = reader.decrypt(pw)
        record('open-correct-password', ok_pw in (1, 2), f'code={ok_pw}')
        wrong = PdfReader(str(pdf_path)).decrypt('wrong-password')
        record('open-wrong-password-rejected', wrong == 0, f'code={wrong}')
        with pikepdf.open(str(pdf_path), password=pw) as pdf:
            enc = pdf.trailer['/Encrypt']
            record('open-aes256-v5r6', str(enc.get('/V')) == '5' and str(enc.get('/R')) == '6'
                   and str(enc.get('/Length')) == '256', f"V={enc.get('/V')} R={enc.get('/R')} L={enc.get('/Length')}")

        # 加密项不渲染应用内/新窗口预览按钮
        view_btns = page.query_selector_all('#resultList .js-view-pdf')
        open_btns = page.query_selector_all('#resultList .js-open-pdf')
        record('open-no-preview-buttons', len(view_btns) == 0 and len(open_btns) == 0,
               f'view={len(view_btns)} open={len(open_btns)}')

        detail_sha, detail_enc = open_detail_sha(page)
        record('open-detail-sha256-match', detail_sha == sha, detail_sha[:16])
        record('open-detail-encrypted-label', '已加密' in detail_enc, detail_enc)

        csv_path = download_first(page, '#exportCsvBtn', OUT / 'open.csv')
        csv_text = csv_path.read_text(encoding='utf-8-sig')
        record('open-csv-encrypted-row', '已加密(AES-256)' in csv_text and 'AES-256' in csv_text and sha in csv_text)
        record('open-csv-no-password', pw not in csv_text and 'Test@2026pw' not in csv_text)

        zip_path = download_first(page, '#zipBtn', OUT / 'open.zip')
        with zipfile.ZipFile(zip_path) as zf:
            manifest = json.loads(zf.read('manifest.json').decode('utf-8'))
        entry = manifest['entries'][0]
        record('open-zip-manifest-meta', entry.get('encrypted') is True
               and entry.get('encryptionMode') == 'open-password'
               and entry.get('encryptionAlgorithm') == 'AES-256'
               and entry.get('sha256') == sha, json.dumps({k: entry.get(k) for k in ('encrypted', 'encryptionMode', 'encryptionAlgorithm', 'sha256')}, ensure_ascii=False)[:160])
        record('open-zip-not-encrypted-container', manifest.get('zipEncryption') is False)
        manifest_text = json.dumps(manifest, ensure_ascii=False)
        record('open-manifest-no-password', pw not in manifest_text)

        ls = page.evaluate("() => JSON.stringify(window.localStorage)")
        record('open-localstorage-no-password', pw not in ls)
        ext = [u for u in requests if u.startswith('http://') or u.startswith('https://')]
        record('open-no-external-request', not ext, f'ext={ext[:3]}')
        record('open-no-pageerror', not errors, str(errors[:2]))
    except Exception as e:
        record('open-case-exception', False, repr(e))
        try:
            record('open-status-debug', False, page.text_content('#statusText') or '')
        except Exception:
            pass
    finally:
        ctx.close()

    # ---------- Case 3: 前端校验拦截 ----------
    ctx, page, errors, requests = new_page(browser)
    try:
        page.set_input_files('#fileInput', str(SAMPLE))
        page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)
        page.select_option('#pdfSecurityMode', 'open-password')
        page.wait_for_selector('#openPwField:not([hidden])', timeout=10000)
        page.fill('#pdfOpenPassword', '123')
        page.fill('#pdfOpenPasswordConfirm', '123')
        page.wait_for_timeout(200)
        disabled_short = page.is_disabled('#runBtn')
        err_short = page.text_content('#err-pdfOpenPassword') or ''
        record('validate-short-password-blocks', disabled_short and len(err_short) > 0, err_short)

        page.fill('#pdfOpenPassword', 'longenough123')
        page.fill('#pdfOpenPasswordConfirm', 'different456')
        page.wait_for_timeout(200)
        disabled_mismatch = page.is_disabled('#runBtn')
        err_mismatch = page.text_content('#err-pdfOpenPasswordConfirm') or ''
        record('validate-mismatch-blocks', disabled_mismatch and len(err_mismatch) > 0, err_mismatch)

        page.select_option('#pdfSecurityMode', 'permissions')
        page.wait_for_selector('#ownerPwField:not([hidden])', timeout=10000)
        page.fill('#pdfOwnerPassword', '123')
        page.fill('#pdfOwnerPasswordConfirm', '123')
        page.wait_for_timeout(200)
        err_owner_short = page.text_content('#err-pdfOwnerPassword') or ''
        record('validate-owner-short-blocks', page.is_disabled('#runBtn') and len(err_owner_short) > 0, err_owner_short)
        record('validate-no-pageerror', not errors, str(errors[:2]))
    except Exception as e:
        record('validate-case-exception', False, repr(e))
    finally:
        ctx.close()

    # ---------- Case 4: 权限声明模式 ----------
    ctx, page, errors, requests = new_page(browser)
    owner_pw = 'Owner@2026'
    try:
        page.set_input_files('#fileInput', str(SAMPLE))
        page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)
        page.select_option('#pdfSecurityMode', 'permissions')
        page.wait_for_selector('#ownerPwField:not([hidden])', timeout=10000)
        page.fill('#pdfOwnerPassword', owner_pw)
        page.fill('#pdfOwnerPasswordConfirm', owner_pw)
        # 默认：打印允许；复制/修改/批注/表单/组装关闭
        page.wait_for_selector('#runBtn:not([disabled])', timeout=10000)
        page.click('#runBtn')
        page.wait_for_selector('#resultList a.js-dl-pdf', timeout=180000)
        pdf_path = download_first(page, '#resultList a.js-dl-pdf', OUT / 'perm.pdf')

        reader = PdfReader(str(pdf_path))
        record('perm-is-encrypted', reader.is_encrypted is True)
        empty_code = reader.decrypt('')
        record('perm-empty-user-password-opens', empty_code in (1, 2), f'code={empty_code}')
        with pikepdf.open(str(pdf_path), password='') as pdf:
            record('perm-flags-modify-copy-denied',
                   pdf.allow.modify_other is False and pdf.allow.extract is False
                   and pdf.allow.modify_annotation is False and pdf.allow.modify_assembly is False,
                   str(pdf.allow))
            record('perm-print-allowed', pdf.allow.print_highres is True and pdf.allow.print_lowres is True)
        with pikepdf.open(str(pdf_path), password=owner_pw) as owner_pdf:
            record('perm-owner-password-opens', owner_pdf is not None)
        detail_sha, detail_enc = open_detail_sha(page)
        record('perm-detail-label', '已加密' in detail_enc, detail_enc)
        record('perm-no-pageerror', not errors, str(errors[:2]))
    except Exception as e:
        record('perm-case-exception', False, repr(e))
    finally:
        ctx.close()

    browser.close()

print('\n==== SUMMARY ====')
failed = [r for r in results if not r['ok']]
for r in results:
    print(('PASS' if r['ok'] else 'FAIL'), r['case'], '-', r['detail'])
print(f'total={len(results)} passed={len(results)-len(failed)} failed={len(failed)}')
raise SystemExit(1 if failed else 0)
