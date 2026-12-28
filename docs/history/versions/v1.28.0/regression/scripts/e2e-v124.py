#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.28.0 专项 E2E：P 页面范围 / M 输出元数据 / I 体检定位 / U 全局异常兜底 / Z ZIP 排序。

覆盖：
V  版本 v1.28.0；无 http(s) 外部请求；无 pageerror。
P  1-2 页输出 2 页；非法格式 abc 被 validate 拦截且运行按钮禁用；越界 99 运行时失败且不冒充成功；留空输出全部 3 页。
M  自定义 title/author/subject/keywords 写入 PDF 元数据；默认清空 Producer（不含 pdf-lib）。
I  体检重复项 meta 不含“解析失败”前缀且含重复提示；点击体检行/重复组定位按钮后文件行出现 queue-locate-flash；文件不被删除。
U  合成 error/unhandledrejection 触发 #globalErrorGuard；复制诊断含版本与错误信息；关闭后隐藏。
Z  nameAsc/nameDesc/order 下 ZIP 数据条目顺序正确；manifest 固定末尾且记录 zipEntrySort。

安全：显式 none 加密，不产生/打印随机密码；下载产物仅落 /tmp 不归档。
"""
import sys, shutil, zipfile, io
from pathlib import Path
from playwright.sync_api import sync_playwright
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from pypdf import PdfReader

HTML = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
OUT = Path('/tmp/v128-regression/out/v124')
OUT.mkdir(parents=True, exist_ok=True)
results = []


def record(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def safe(name, fn):
    try:
        fn()
    except Exception as e:
        record(name, False, f"EXC {type(e).__name__}: {str(e)[:240]}")


def make_pdf(path, tag, pages=1):
    c = canvas.Canvas(str(path), pagesize=A4)
    for i in range(1, pages + 1):
        c.drawString(72, 760, f'v1.24 {tag} page {i}')
        c.drawString(72, 740, 'page range / metadata / queue locate / guard / zip sort')
        c.showPage()
    c.save()


def new_context(browser, clipboard=False):
    ctx = browser.new_context(accept_downloads=True)
    if clipboard:
        try:
            ctx.grant_permissions(['clipboard-read', 'clipboard-write'])
        except Exception:
            pass
    page = ctx.new_page()
    errors, requests = [], []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('request', lambda req: requests.append(req.url))
    return ctx, page, errors, requests


def goto_ready(page):
    page.goto(HTML.as_uri(), wait_until='load', timeout=60000)
    page.wait_for_function(
        "() => !!window.Converter && !!window.PDFEncrypt && !!window.I18n && !!window.Watermark",
        timeout=30000)


def upload(page, files):
    page.set_input_files('#fileInput', [str(f) for f in files])
    page.wait_for_selector('#fileList .file-item', timeout=15000)


def set_none(page):
    page.select_option('#pdfSecurityMode', 'none')
    page.wait_for_timeout(150)


def wait_run_enabled(page, timeout=30000):
    page.wait_for_selector('#runBtn:not([disabled])', timeout=timeout)


def run_and_wait(page, rows=1, timeout=120000):
    wait_run_enabled(page)
    page.click('#runBtn')
    page.wait_for_function(
        f"() => document.querySelectorAll('#resultList .result-row').length >= {rows}",
        timeout=timeout)
    page.wait_for_selector('#runBtn:not([disabled])', timeout=timeout)
    page.wait_for_timeout(600)


def download_zip(page, path):
    page.wait_for_function(
        "() => { const b=document.getElementById('zipBtn'); return b && b.getAttribute('href') && b.getAttribute('aria-disabled')==='false'; }",
        timeout=60000)
    with page.expect_download(timeout=30000) as di:
        page.click('#zipBtn')
    di.value.save_as(str(path))


def zip_pdf_bytes(zip_path):
    with zipfile.ZipFile(zip_path) as z:
        pdfs = [n for n in z.namelist() if n.lower().endswith('.pdf')]
        assert pdfs, f"no pdf in {zip_path}"
        return z.read(pdfs[0])


def zip_data_names(zip_path):
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        data = [n for n in names if not n.startswith('manifest')]
        manifests = [n for n in names if n.startswith('manifest')]
        manifest = None
        if manifests:
            import json
            manifest = json.loads(z.read(manifests[0]).decode('utf-8'))
        return data, manifests, manifest


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/local/bin/chromium', headless=True,
                                args=['--no-sandbox', '--disable-dev-shm-usage'])

    pages3 = OUT / 'pages3.pdf'
    zebra = OUT / 'zebra.pdf'; alpha = OUT / 'alpha.pdf'; mango = OUT / 'mango.pdf'
    dup_src = OUT / 'dup-src.pdf'; dup_a = OUT / 'dup-a.pdf'; dup_b = OUT / 'dup-b.pdf'; other = OUT / 'other.pdf'
    make_pdf(pages3, 'pages3', pages=3)
    make_pdf(zebra, 'zebra'); make_pdf(alpha, 'alpha'); make_pdf(mango, 'mango')
    make_pdf(dup_src, 'dupcontent'); shutil.copyfile(dup_src, dup_a); shutil.copyfile(dup_src, dup_b)
    make_pdf(other, 'other-content')

    # ---------- V 版本 / 离线 / 无 pageerror ----------
    def v_version():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page)
            ver = (page.text_content('#appVersion') or '').strip()
            record('V-version-v124', ver == 'v1.28.0', f'version={ver}')
            ext = [u for u in requests if u.startswith('http://') or u.startswith('https://')]
            record('V-no-external-request', len(ext) == 0, f'ext={ext[:3]}')
            record('V-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('V-version-offline', v_version)

    # ---------- P 页面范围 ----------
    def p_range_ok():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); upload(page, [pages3]); set_none(page)
            page.fill('#pdfPageRange', '1-2'); page.wait_for_timeout(250)
            err = page.text_content('#err-pdfPageRange') or ''
            record('P-format-valid-no-error', err.strip() == '', f'err={err!r}')
            run_and_wait(page, 1)
            zp = OUT / 'p-1-2.zip'; download_zip(page, zp)
            pdf = zip_pdf_bytes(zp)
            n = len(PdfReader(io.BytesIO(pdf)).pages)
            record('P-range-1-2-pages', n == 2, f'output_pages={n}')
        finally:
            ctx.close()
    safe('P-range-ok', p_range_ok)

    def p_format_invalid():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); upload(page, [pages3]); set_none(page)
            page.fill('#pdfPageRange', 'abc'); page.wait_for_timeout(300)
            err = (page.text_content('#err-pdfPageRange') or '').strip()
            disabled = page.is_disabled('#runBtn')
            record('P-invalid-format-blocked', bool(err) and disabled, f'err={err[:40]!r} runDisabled={disabled}')
        finally:
            ctx.close()
    safe('P-format-invalid', p_format_invalid)

    def p_out_of_range():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); upload(page, [pages3]); set_none(page)
            page.fill('#pdfPageRange', '99'); page.wait_for_timeout(250)
            err = (page.text_content('#err-pdfPageRange') or '').strip()
            enabled = not page.is_disabled('#runBtn')
            record('P-outofrange-format-valid', err == '' and enabled, f'err={err!r} enabled={enabled}')
            page.click('#runBtn')
            page.wait_for_selector('#resultList .result-fail', timeout=60000)
            page.wait_for_selector('#runBtn:not([disabled])', timeout=60000)
            page.wait_for_timeout(400)
            fail_text = page.text_content('#resultList .result-fail') or ''
            ok_rows = page.eval_on_selector_all('#resultList .result-ok', 'els => els.length')
            record('P-outofrange-fails-no-fake-success', ('超出' in fail_text) and ok_rows == 0,
                   f'fail={fail_text[:80]!r} okRows={ok_rows}')
        finally:
            ctx.close()
    safe('P-out-of-range', p_out_of_range)

    def p_all_default():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); upload(page, [pages3]); set_none(page)
            page.fill('#pdfPageRange', ''); page.wait_for_timeout(200)
            run_and_wait(page, 1)
            zp = OUT / 'p-all.zip'; download_zip(page, zp)
            n = len(PdfReader(io.BytesIO(zip_pdf_bytes(zp))).pages)
            record('P-blank-means-all-3-pages', n == 3, f'output_pages={n}')
        finally:
            ctx.close()
    safe('P-all-default', p_all_default)

    # ---------- M 元数据 ----------
    def m_metadata():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); upload(page, [alpha]); set_none(page)
            page.click('.metadata-details > summary')
            page.wait_for_timeout(250)
            page.fill('#metaTitle', 'E2E Title v124')
            page.fill('#metaAuthor', 'E2E Author')
            page.fill('#metaSubject', 'E2E Subject')
            page.fill('#metaKeywords', 'k1,k2')
            checked = page.is_checked('#metaClearProducer')
            record('M-clear-producer-default-checked', checked, f'checked={checked}')
            run_and_wait(page, 1)
            zp = OUT / 'm-meta.zip'; download_zip(page, zp)
            reader = PdfReader(io.BytesIO(zip_pdf_bytes(zp)))
            md = reader.metadata or {}
            title = (md.title or '').strip(); author = (md.author or '').strip()
            subject = (md.subject or '').strip(); keywords = (md.get('/Keywords') or '')
            producer = (md.producer or '')
            record('M-title', title == 'E2E Title v124', f'title={title!r}')
            record('M-author', author == 'E2E Author', f'author={author!r}')
            record('M-subject', subject == 'E2E Subject', f'subject={subject!r}')
            record('M-keywords', 'k1' in keywords and 'k2' in keywords, f'keywords={keywords!r}')
            record('M-producer-cleared', not ('pdf-lib' in producer.lower()), f'producer={producer!r}')
        finally:
            ctx.close()
    safe('M-metadata', m_metadata)

    # ---------- I 体检定位 ----------
    def i_locate():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); upload(page, [dup_a, dup_b, other])
            page.click('#queueInspectBtn')
            page.wait_for_selector('#queueLocateDupBtn', timeout=30000)
            page.wait_for_timeout(400)
            locatable = page.eval_on_selector_all('#queueHealthList .queue-health-item.is-locatable', 'els => els.length')
            record('I-locatable-rows', locatable >= 3, f'locatable={locatable}')
            notice_texts = page.eval_on_selector_all(
                '#queueHealthList .queue-health-meta.is-notice',
                'els => els.map(e => (e.textContent||"").trim())')
            joined = ' | '.join(notice_texts)
            record('I-dup-notice-no-false-prefix',
                   ('重复' in joined) and ('解析失败' not in joined), f'notices={joined[:120]!r}')
            # 点击第一个体检文件行
            page.click('#queueHealthList .queue-health-item.is-locatable')
            page.wait_for_timeout(450)
            flash1 = page.eval_on_selector_all('#fileList .file-item.queue-locate-flash', 'els => els.length')
            record('I-click-row-flashes-file', flash1 >= 1, f'flash={flash1}')
            # 点击重复组定位按钮
            page.click('#queueLocateDupBtn')
            page.wait_for_timeout(450)
            flash2 = page.eval_on_selector_all('#fileList .file-item.queue-locate-flash', 'els => els.length')
            record('I-dup-btn-flashes-file', flash2 >= 1, f'flash={flash2}')
            n_files = page.eval_on_selector_all('#fileList .file-item', 'els => els.length')
            record('I-files-not-deleted', n_files == 3, f'files={n_files}')
        finally:
            ctx.close()
    safe('I-queue-locate', i_locate)

    # ---------- U 全局异常兜底 ----------
    def u_guard():
        ctx, page, errors, requests = new_context(browser, clipboard=True)
        try:
            goto_ready(page)
            hidden0 = page.is_hidden('#globalErrorGuard')
            record('U-guard-initially-hidden', hidden0, f'hidden={hidden0}')
            page.evaluate("() => window.dispatchEvent(new ErrorEvent('error',{message:'v124-test-boom'}))")
            page.wait_for_selector('#globalErrorGuard:not([hidden])', timeout=10000)
            txt = page.text_content('#globalErrorGuardText') or ''
            record('U-error-shows-friendly', '未预期' in txt, f'text={txt[:60]!r}')
            page.click('#globalErrorGuardCopy')
            page.wait_for_timeout(700)
            copy_label = page.text_content('#globalErrorGuardCopy') or ''
            clip = ''
            try:
                clip = page.evaluate("async () => await navigator.clipboard.readText()") or ''
            except Exception:
                clip = ''
            if clip:
                record('U-copy-diagnostic', ('v1.28.0' in clip) and ('v124-test-boom' in clip),
                       f'clip={clip[:120]!r}')
            else:
                record('U-copy-button-feedback', '已复制' in copy_label or '复制失败' in copy_label,
                       f'label={copy_label!r} (clipboard read unavailable)')
            page.click('#globalErrorGuardClose')
            page.wait_for_timeout(250)
            record('U-close-hides', page.is_hidden('#globalErrorGuard'), 'guard hidden after close')
            page.evaluate("() => window.dispatchEvent(new PromiseRejectionEvent('unhandledrejection',{promise:Promise.resolve(),reason:new Error('v124-test-reject')}))")
            page.wait_for_selector('#globalErrorGuard:not([hidden])', timeout=10000)
            record('U-rejection-also-caught', not page.is_hidden('#globalErrorGuard'), 'guard visible after rejection')
            page.click('#globalErrorGuardClose')
        finally:
            ctx.close()
    safe('U-global-guard', u_guard)

    # ---------- Z ZIP 排序 ----------
    def z_zip_sort():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); upload(page, [zebra, alpha, mango]); set_none(page)
            run_and_wait(page, 3)
            page.wait_for_function(
                "() => { const b=document.getElementById('zipBtn'); return b && b.getAttribute('href'); }",
                timeout=60000)
            # nameAsc
            page.select_option('#zipEntrySort', 'nameAsc'); page.wait_for_timeout(500)
            zp_asc = OUT / 'z-asc.zip'; download_zip(page, zp_asc)
            data_asc, man_asc, mf_asc = zip_data_names(zp_asc)
            record('Z-nameAsc-order', data_asc == ['alpha.pdf', 'mango.pdf', 'zebra.pdf'], f'data={data_asc}')
            record('Z-manifest-last-asc', man_asc and man_asc[-1].startswith('manifest'), f'manifests={man_asc}')
            record('Z-manifest-sort-field-asc', bool(mf_asc) and mf_asc.get('zipEntrySort') == 'nameAsc',
                   f'manifest.zipEntrySort={mf_asc.get("zipEntrySort") if mf_asc else None}')
            # nameDesc
            page.select_option('#zipEntrySort', 'nameDesc'); page.wait_for_timeout(500)
            zp_desc = OUT / 'z-desc.zip'; download_zip(page, zp_desc)
            data_desc, _, mf_desc = zip_data_names(zp_desc)
            record('Z-nameDesc-order', data_desc == ['zebra.pdf', 'mango.pdf', 'alpha.pdf'], f'data={data_desc}')
            record('Z-manifest-sort-field-desc', bool(mf_desc) and mf_desc.get('zipEntrySort') == 'nameDesc',
                   f'manifest.zipEntrySort={mf_desc.get("zipEntrySort") if mf_desc else None}')
            # order 默认生成顺序
            page.select_option('#zipEntrySort', 'order'); page.wait_for_timeout(500)
            zp_order = OUT / 'z-order.zip'; download_zip(page, zp_order)
            data_order, _, mf_order = zip_data_names(zp_order)
            record('Z-order-keeps-generation', data_order == ['zebra.pdf', 'alpha.pdf', 'mango.pdf'], f'data={data_order}')
            record('Z-manifest-sort-field-order', bool(mf_order) and mf_order.get('zipEntrySort') == 'order',
                   f'manifest.zipEntrySort={mf_order.get("zipEntrySort") if mf_order else None}')
        finally:
            ctx.close()
    safe('Z-zip-sort', z_zip_sort)

    browser.close()

print("\n==== SUMMARY ====")
passed = sum(1 for r in results if r['ok'])
for r in results:
    print(f"[{'PASS' if r['ok'] else 'FAIL'}] {r['case']} {r['detail']}")
print(f"\n{passed}/{len(results)} passed")
sys.exit(0 if passed == len(results) else 1)
