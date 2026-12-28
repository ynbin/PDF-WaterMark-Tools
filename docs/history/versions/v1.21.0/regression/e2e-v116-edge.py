#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.16.0 边界/负向：超长 UTF-8 密码、加密失败不回退明文。"""
from pathlib import Path
from playwright.sync_api import sync_playwright

HTML = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
SAMPLE = Path('/tmp/pdf-encrypt-check/sample-text.pdf')
results = []


def record(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/local/bin/chromium', headless=True,
                                args=['--no-sandbox', '--disable-dev-shm-usage'])

    # Case 5: 超长 UTF-8（128 个汉字 = 384 字节）应被拦截
    ctx = browser.new_context(accept_downloads=True)
    page = ctx.new_page()
    try:
        page.goto(HTML.as_uri(), wait_until='load', timeout=60000)
        page.wait_for_function('() => !!window.PDFEncrypt', timeout=30000)
        page.set_input_files('#fileInput', str(SAMPLE))
        page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)
        page.select_option('#pdfSecurityMode', 'open-password')
        page.wait_for_selector('#openPwField:not([hidden])', timeout=10000)
        long_pw = '密' * 128
        page.fill('#pdfOpenPassword', long_pw)
        page.fill('#pdfOpenPasswordConfirm', long_pw)
        page.wait_for_timeout(200)
        disabled = page.is_disabled('#runBtn')
        err = page.text_content('#err-pdfOpenPassword') or ''
        record('utf8-overlong-blocked', disabled and ('字节' in err or '127' in err), err)
    except Exception as e:
        record('utf8-case-exception', False, repr(e))
    finally:
        ctx.close()

    # Case 6: 加密库抛错时不得回退明文（无成功下载链接，出现失败行）
    ctx = browser.new_context(accept_downloads=True)
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    try:
        page.goto(HTML.as_uri(), wait_until='load', timeout=60000)
        page.wait_for_function('() => !!window.PDFEncrypt', timeout=30000)
        page.set_input_files('#fileInput', str(SAMPLE))
        page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)
        page.select_option('#pdfSecurityMode', 'open-password')
        page.wait_for_selector('#openPwField:not([hidden])', timeout=10000)
        page.fill('#pdfOpenPassword', 'Test@2026pw')
        page.fill('#pdfOpenPasswordConfirm', 'Test@2026pw')
        page.wait_for_selector('#runBtn:not([disabled])', timeout=10000)
        # 注入加密失败
        page.evaluate("() => { window.PDFEncrypt.encryptPDF = function () { throw new Error('simulated encrypt failure'); }; }")
        page.click('#runBtn')
        page.wait_for_selector('#resultList a.js-dl-pdf, #resultList .result-fail', timeout=180000)
        success_links = page.query_selector_all('#resultList a.js-dl-pdf')
        fail_rows = page.query_selector_all('#resultList .result-fail')
        record('encrypt-failure-no-plaintext-download', len(success_links) == 0,
               f'success_links={len(success_links)} fail_rows={len(fail_rows)}')
        status = page.text_content('#statusText') or ''
        record('encrypt-failure-status-shown', ('失败' in status or '错误' in status or len(fail_rows) > 0), status[:80])
        record('encrypt-failure-no-uncaught-pageerror', not errors, str(errors[:2]))
    except Exception as e:
        record('encrypt-fail-case-exception', False, repr(e))
    finally:
        ctx.close()

    browser.close()

print('\n==== EDGE SUMMARY ====')
failed = [r for r in results if not r['ok']]
for r in results:
    print(('PASS' if r['ok'] else 'FAIL'), r['case'], '-', r['detail'])
print(f'total={len(results)} passed={len(results)-len(failed)} failed={len(failed)}')
raise SystemExit(1 if failed else 0)
