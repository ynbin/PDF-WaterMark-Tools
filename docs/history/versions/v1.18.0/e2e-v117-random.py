#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.17.0 端到端专项：每文件随机密码（random 模式）。

覆盖：
- 双文件批量：每文件独立 16-18 位、四类字符、互不相同；AES-256/V5/R6/256。
- 详情弹窗默认掩码 -> 显示明文；与主动导出的密码清单 CSV 一致。
- 正确密码可解密、错误密码被拒；SHA-256 与清单/下载字节一致。
- 密码零落地：localStorage / 结果 CSV / ZIP manifest 均不含密码。
- 加密项无应用内预览按钮；清单按钮显隐；零外部请求、无 pageerror。
- UI 回归：无结果时清单按钮隐藏；切回 none 后随机说明区隐藏。
"""
import csv
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader
import pikepdf
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

HTML = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
OUT = Path('/tmp/v118-build/regression-out/v117')
OUT.mkdir(parents=True, exist_ok=True)

results = []
PW_RE = re.compile(r'^[A-Za-z0-9!@#$%^&*\-_=+?]{16,18}$')


def record(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def make_sample(path, line):
    c = canvas.Canvas(str(path), pagesize=A4)
    c.drawString(72, 760, 'v1.17 random-password E2E sample')
    c.drawString(72, 740, line)
    c.drawString(72, 720, '0123456789 !@#$%^&* -_=+?')
    c.showPage()
    c.save()


def new_page(browser):
    context = browser.new_context(accept_downloads=True)
    page = context.new_page()
    errors, requests = [], []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('request', lambda req: requests.append(req.url))
    page.goto(HTML.as_uri(), wait_until='load', timeout=60000)
    page.wait_for_function('() => !!window.Converter && !!window.PDFEncrypt && !!window.I18n', timeout=30000)
    return context, page, errors, requests


def download_nth(page, selector, n, path, timeout=120000):
    loc = page.locator(selector).nth(n)
    with page.expect_download(timeout=timeout) as info:
        loc.click()
    dl = info.value
    dl.save_as(str(path))
    return path


def download_first(page, selector, path, timeout=120000):
    return download_nth(page, selector, 0, path, timeout)


def file_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_detail_password(page, n):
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


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/local/bin/chromium', headless=True,
                                args=['--no-sandbox', '--disable-dev-shm-usage'])

    a = OUT / 'sample-a.pdf'
    b = OUT / 'sample-b.pdf'
    make_sample(a, 'Alpha sample: the quick brown fox.')
    make_sample(b, 'Beta sample: jumps over the lazy dog.')

    # ---------- Case 1: 双文件 random 模式全链路 ----------
    ctx, page, errors, requests = new_page(browser)
    try:
        page.set_input_files('#fileInput', [str(a), str(b)])
        page.wait_for_function(
            "() => document.querySelectorAll('#fileList .file-row, #fileList li').length >= 2",
            timeout=15000)
        page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)

        page.select_option('#pdfSecurityMode', 'random')
        page.wait_for_selector('#randomPwField:not([hidden])', timeout=10000)
        page.wait_for_function("() => document.getElementById('openPwField').hidden === true", timeout=10000)
        record('random-ui-fields', page.is_visible('#randomPwField') and not page.is_visible('#openPwField'))
        record('random-run-enabled-without-manual-pw', not page.is_disabled('#runBtn'))

        page.click('#runBtn')
        page.wait_for_function(
            "() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 2", timeout=240000)
        page.wait_for_function(
            "() => { const z=document.querySelector('#zipBtn'); return z && z.getAttribute('href'); }",
            timeout=120000)
        record('random-two-success-rows',
               page.locator('#resultList a.js-dl-pdf').count() == 2
               and page.locator('#resultList .result-fail').count() == 0)
        record('random-export-btn-visible', page.is_visible('#exportRandomPwBtn'))

        pdf0 = download_nth(page, '#resultList a.js-dl-pdf', 0, OUT / 'random-0.pdf')
        pdf1 = download_nth(page, '#resultList a.js-dl-pdf', 1, OUT / 'random-1.pdf')
        sha0, sha1 = file_sha256(pdf0), file_sha256(pdf1)

        pw0 = read_detail_password(page, 0)
        pw1 = read_detail_password(page, 1)

        record('pw0-format', bool(PW_RE.match(pw0)) and 16 <= len(pw0) <= 18, f'len={len(pw0)}')
        record('pw1-format', bool(PW_RE.match(pw1)) and 16 <= len(pw1) <= 18, f'len={len(pw1)}')
        for label, pw in (('pw0', pw0), ('pw1', pw1)):
            record(f'{label}-four-classes',
                   any(c.isupper() for c in pw) and any(c.islower() for c in pw)
                   and any(c.isdigit() for c in pw) and any(c in '!@#$%^&*-_=+?' for c in pw))
        record('pw-distinct-per-file', pw0 != pw1)

        # 解密验证
        for idx, (pdf, pw, sha) in enumerate(((pdf0, pw0, sha0), (pdf1, pw1, sha1))):
            reader = PdfReader(str(pdf))
            record(f'pdf{idx}-encrypted', reader.is_encrypted is True)
            code = reader.decrypt(pw)
            record(f'pdf{idx}-correct-password', code in (1, 2), f'code={code}')
            wrong = PdfReader(str(pdf)).decrypt('WrongPass123!')
            record(f'pdf{idx}-wrong-password-rejected', wrong == 0, f'code={wrong}')
            with pikepdf.open(str(pdf), password=pw) as pdfdoc:
                enc = pdfdoc.trailer['/Encrypt']
                record(f'pdf{idx}-aes256-v5r6',
                       str(enc.get('/V')) == '5' and str(enc.get('/R')) == '6'
                       and str(enc.get('/Length')) == '256',
                       f"V={enc.get('/V')} R={enc.get('/R')} L={enc.get('/Length')}")

        # 导出密码清单 CSV
        list_path = download_first(page, '#exportRandomPwBtn', OUT / 'password-list.csv')
        list_text = list_path.read_text(encoding='utf-8-sig')
        rows = list(csv.reader(io.StringIO(list_text)))
        header = rows[0]
        record('list-csv-header', '打开密码' in header and 'SHA-256指纹' in header, str(header))
        data_rows = [r for r in rows[1:] if r and any(x.strip() for x in r)]
        record('list-csv-two-rows', len(data_rows) == 2, f'rows={len(data_rows)}')
        list_pws = [r[3] for r in data_rows]
        list_shas = [r[4] for r in data_rows]
        list_out_names = [r[2] for r in data_rows]
        record('list-matches-detail-pw0', pw0 in list_pws, f'list={[p[:4] for p in list_pws]}')
        record('list-matches-detail-pw1', pw1 in list_pws)
        record('list-sha-matches-file0', sha0 in list_shas)
        record('list-sha-matches-file1', sha1 in list_shas)
        record('list-row-fields-nonempty',
               all(r[1] and r[2] and PW_RE.match(r[3]) and len(r[4]) == 64 for r in data_rows),
               str(list_out_names))

        # 密码零落地：localStorage
        ls = page.evaluate("() => JSON.stringify(window.localStorage)")
        record('localstorage-no-pw0', pw0 not in ls and pw1 not in ls)

        # 结果 CSV 不含密码
        result_csv = download_first(page, '#exportCsvBtn', OUT / 'result.csv')
        csv_text = result_csv.read_text(encoding='utf-8-sig')
        record('result-csv-no-passwords', pw0 not in csv_text and pw1 not in csv_text)
        record('result-csv-encrypted-label', '已加密(AES-256)' in csv_text)

        # ZIP manifest 不含密码，且条目元数据为 random
        zip_path = download_first(page, '#zipBtn', OUT / 'random.zip')
        with zipfile.ZipFile(zip_path) as zf:
            manifest = json.loads(zf.read('manifest.json').decode('utf-8'))
        manifest_text = json.dumps(manifest, ensure_ascii=False)
        record('zip-manifest-no-passwords', pw0 not in manifest_text and pw1 not in manifest_text)
        entries = manifest.get('entries', [])
        record('zip-manifest-random-meta',
               len(entries) == 2 and all(e.get('encrypted') is True
                                         and e.get('encryptionMode') == 'random'
                                         and e.get('encryptionAlgorithm') == 'AES-256'
                                         and e.get('sha256') for e in entries),
               json.dumps([{k: e.get(k) for k in ('encrypted', 'encryptionMode', 'sha256')} for e in entries],
                          ensure_ascii=False)[:200])
        record('zip-container-not-encrypted', manifest.get('zipEncryption') is False)

        # 加密项无应用内/新窗口预览按钮
        record('no-preview-buttons',
               page.locator('#resultList .js-view-pdf').count() == 0
               and page.locator('#resultList .js-open-pdf').count() == 0)

        ext = [u for u in requests if u.startswith('http://') or u.startswith('https://')]
        record('no-external-request', not ext, f'ext={ext[:3]}')
        record('no-pageerror', not errors, str(errors[:2]))
    except Exception as e:
        record('case1-exception', False, repr(e))
        try:
            record('case1-status-debug', False, page.text_content('#statusText') or '')
        except Exception:
            pass
    finally:
        ctx.close()

    # ---------- Case 2: 无结果时清单按钮隐藏；切回 none 随机区隐藏 ----------
    ctx, page, errors, requests = new_page(browser)
    try:
        page.select_option('#pdfSecurityMode', 'random')
        page.wait_for_selector('#randomPwField:not([hidden])', timeout=10000)
        record('empty-export-btn-hidden', page.locator('#exportRandomPwBtn').is_hidden())
        page.select_option('#pdfSecurityMode', 'none')
        page.wait_for_function("() => document.getElementById('randomPwField').hidden === true", timeout=10000)
        record('switch-back-none-hides-random', page.locator('#randomPwField').is_hidden())
        record('case2-no-pageerror', not errors, str(errors[:2]))
    except Exception as e:
        record('case2-exception', False, repr(e))
    finally:
        ctx.close()

    browser.close()

print('\n==== SUMMARY ====')
failed = [r for r in results if not r['ok']]
for r in results:
    print(('PASS' if r['ok'] else 'FAIL'), r['case'], '-', r['detail'])
print(f'total={len(results)} passed={len(results)-len(failed)} failed={len(failed)}')
raise SystemExit(1 if failed else 0)
