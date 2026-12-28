#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.28.0 专项 E2E（第二周期第7次触发，收官）：
C 水印文字实时字数 + 超长预警（含中英文）。
B 结果详情弹窗内“下载此结果”（blob 下载为合法 PDF）。
A 生成完成自动滚动结果区 + 焦点管理（activeElement=#results）。
D prefers-reduced-motion 动效降级（媒体查询运行时生效）。
E 运行历史状态筛选（全部/成功/失败/取消）+ 关键词搜索 + 空筛选态。
V 版本 v1.28.0 / file:// 零外部请求 / 无 pageerror；Y 新增控件英文文案。
安全：全部本地 file://；不产生/打印密码；产物仅落 /tmp/v128-e2e。
"""
import sys, os
from pathlib import Path
from playwright.sync_api import sync_playwright
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

HTML = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
OUT = Path('/tmp/v128-e2e'); OUT.mkdir(parents=True, exist_ok=True)
results = []

def record(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")

def safe(name, fn):
    try:
        fn()
    except Exception as e:
        record(name, False, f"EXC {type(e).__name__}: {str(e)[:300]}")

def make_pdf(path, tag, pages=1):
    c = canvas.Canvas(str(path), pagesize=A4)
    for i in range(1, pages + 1):
        c.drawString(72, 760, f'v1.28 {tag} page {i}')
        c.drawString(72, 740, 'wm-count / detail-download / scroll-focus / reduced-motion / history-filter')
        c.showPage()
    c.save()

def new_context(browser, init_script=None, reduced_motion=None):
    kw = {'accept_downloads': True}
    if reduced_motion:
        kw['reduced_motion'] = reduced_motion
    ctx = browser.new_context(**kw)
    if init_script:
        ctx.add_init_script(init_script)
    page = ctx.new_page()
    errors, requests = [], []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('request', lambda req: requests.append(req.url))
    return ctx, page, errors, requests

def goto_ready(page):
    page.goto(HTML.as_uri(), wait_until='load', timeout=60000)
    page.wait_for_function(
        "() => !!window.Converter && !!window.PDFEncrypt && !!window.I18n && !!window.Watermark", timeout=30000)

def set_zh(page):
    page.select_option('#langSelect', 'zh'); page.wait_for_timeout(200)

def set_en(page):
    page.select_option('#langSelect', 'en'); page.wait_for_timeout(200)

def upload(page, files):
    page.set_input_files('#fileInput', [str(f) for f in files])
    page.wait_for_selector('#fileList .file-item', timeout=15000)

def set_none(page):
    page.select_option('#pdfSecurityMode', 'none'); page.wait_for_timeout(120)

def wait_run_enabled(page, timeout=30000):
    page.wait_for_selector('#runBtn:not([disabled])', timeout=timeout)

def run_and_wait(page, rows=1, timeout=120000):
    wait_run_enabled(page); page.click('#runBtn')
    page.wait_for_function(f"() => document.querySelectorAll('#resultList .result-row').length >= {rows}", timeout=timeout)
    page.wait_for_selector('#runBtn:not([disabled])', timeout=timeout)
    page.wait_for_timeout(700)

def seed_history(page, records):
    page.evaluate("(d)=>localStorage.setItem('wb-image-pdf-run-history-v1', JSON.stringify(d))", records)
    goto_ready(page); set_zh(page)

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/local/bin/chromium', headless=True,
                                args=['--no-sandbox', '--disable-dev-shm-usage'])
    s1 = OUT / 'sample1.pdf'; s2 = OUT / 'sample2.pdf'
    make_pdf(s1, 'one', 1); make_pdf(s2, 'two', 2)

    # ---------- V 版本 / 离线 / pageerror ----------
    def v_version():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page)
            ver = (page.text_content('#appVersion') or '').strip()
            record('V-version-v128', ver == 'v1.28.0', f'version={ver}')
            ext = [u for u in requests if u.startswith('http://') or u.startswith('https://')]
            record('V-no-external-request', len(ext) == 0, f'ext={ext[:3]}')
            record('V-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('V-version-offline', v_version)

    # ---------- C 水印字数 + 预警 ----------
    def c_wm_count():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_zh(page)
            init = (page.text_content('#wmTextCount') or '').strip()
            ta_len = page.eval_on_selector('#wmText', 'e=>e.value.length')
            record('C-init-render', init == f'{ta_len}/120 字' and ta_len <= 60,
                   f'init={init!r} taLen={ta_len}')
            page.fill('#wmText', 'abcdefghij')
            page.wait_for_timeout(120)
            c10 = (page.text_content('#wmTextCount') or '').strip()
            record('C-count-10', c10 == '10/120 字', f'count={c10!r}')
            warn_hidden_10 = page.is_hidden('#wmTextWarn')
            record('C-no-warn-under-limit', warn_hidden_10, f'warnHidden={warn_hidden_10}')
            page.fill('#wmText', 'A' * 70)
            page.wait_for_timeout(120)
            warn_visible = page.is_visible('#wmTextWarn')
            warn_text = (page.text_content('#wmTextWarn') or '').strip()
            is_warn = page.eval_on_selector('#wmTextCount', 'e=>e.classList.contains("is-warn")')
            record('C-warn-over-limit', warn_visible and is_warn and '溢出' in warn_text,
                   f'visible={warn_visible} isWarn={is_warn} text={warn_text[:40]!r}')
            page.fill('#wmText', '短')
            page.wait_for_timeout(120)
            warn_hidden_2 = page.is_hidden('#wmTextWarn')
            is_warn_2 = page.eval_on_selector('#wmTextCount', 'e=>e.classList.contains("is-warn")')
            record('C-warn-cleared', warn_hidden_2 and not is_warn_2, f'hidden={warn_hidden_2} isWarn={is_warn_2}')
            record('C-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('C-wm-text-count', c_wm_count)

    def c_wm_count_en():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_en(page)
            page.fill('#wmText', 'hello')
            page.wait_for_timeout(120)
            txt = (page.text_content('#wmTextCount') or '').strip()
            record('C-en-chars', txt == '5/120 chars', f'text={txt!r}')
            record('C-en-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('C-wm-count-en', c_wm_count_en)

    # ---------- B 详情弹窗下载 ----------
    def b_detail_download():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_zh(page)
            upload(page, [s1]); set_none(page); run_and_wait(page, 1)
            page.click('#resultList .result-row:first-child .js-result-detail')
            page.wait_for_selector('#resultDetailModal:not([hidden])', timeout=10000)
            btn_visible = page.is_visible('#detailDownloadBtn')
            href = page.get_attribute('#detailDownloadBtn', 'href') or ''
            dl_attr = page.get_attribute('#detailDownloadBtn', 'download') or ''
            record('B-btn-visible-blob', btn_visible and href.startswith('blob:'),
                   f'visible={btn_visible} href={href[:24]} download={dl_attr!r}')
            with page.expect_download(timeout=20000) as di:
                page.click('#detailDownloadBtn')
            dl = di.value
            out = OUT / 'detail-download.pdf'; dl.save_as(str(out))
            head = out.read_bytes()[:5]
            record('B-download-pdf', head == b'%PDF-' and out.stat().st_size > 1000,
                   f'head={head!r} size={out.stat().st_size} name={dl.suggested_filename!r}')
            page.keyboard.press('Escape')
            page.wait_for_selector('#resultDetailModal', state='hidden', timeout=5000)
            record('B-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('B-detail-download', b_detail_download)

    # ---------- A 自动滚动 + 焦点 ----------
    def a_scroll_focus():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_zh(page)
            upload(page, [s1]); set_none(page); run_and_wait(page, 1)
            results_visible = page.is_visible('#results')
            active_id = page.evaluate("()=>document.activeElement ? document.activeElement.id : ''")
            record('A-results-visible', results_visible, f'visible={results_visible}')
            record('A-focus-results', active_id == 'results', f'activeElement={active_id!r}')
            record('A-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('A-scroll-focus', a_scroll_focus)

    # ---------- D reduced-motion 运行时降级 ----------
    def d_reduced_motion():
        ctx, page, errors, requests = new_context(browser, reduced_motion='reduce')
        try:
            goto_ready(page); set_zh(page)
            matches = page.evaluate("()=>window.matchMedia('(prefers-reduced-motion: reduce)').matches")
            record('D-media-matches', matches is True, f'matches={matches}')
            upload(page, [s1]); set_none(page); run_and_wait(page, 1)
            dur = page.eval_on_selector('#runBtn', 'e=>parseFloat(getComputedStyle(e).transitionDuration)||0')
            record('D-transition-overridden', dur <= 0.0011, f'transitionDuration={dur}s')
            active_id = page.evaluate("()=>document.activeElement ? document.activeElement.id : ''")
            record('D-focus-still-works', active_id == 'results', f'active={active_id!r}')
            record('D-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('D-reduced-motion', d_reduced_motion)

    # ---------- E 历史筛选 + 搜索 ----------
    seed = [
        {"id": "h1", "startedAt": "2026-12-12T09:00:00.000Z", "finishedAt": "2026-12-12T09:01:00.000Z",
         "version": "v1.28.0", "trigger": "generate", "ok": 1, "total": 1, "failed": 0, "skipped": 0,
         "cancelled": 0, "bytes": 12345, "durationMs": 1200, "zipName": "out.zip"},
        {"id": "h2", "startedAt": "2026-12-12T09:10:00.000Z", "finishedAt": "2026-12-12T09:11:00.000Z",
         "version": "v1.26.0", "trigger": "retry", "ok": 0, "total": 1, "failed": 1, "skipped": 0,
         "cancelled": 0, "bytes": 0, "durationMs": 800, "zipName": ""},
        {"id": "h3", "startedAt": "2026-12-12T09:20:00.000Z", "finishedAt": "2026-12-12T09:21:00.000Z",
         "version": "v1.28.0", "trigger": "generate", "ok": 1, "total": 2, "failed": 0, "skipped": 0,
         "cancelled": 0, "bytes": 23456, "durationMs": 1500, "zipName": "out2.zip"},
        {"id": "h4", "startedAt": "2026-12-12T09:30:00.000Z", "finishedAt": "2026-12-12T09:31:00.000Z",
         "version": "v1.28.0", "trigger": "generate", "ok": 0, "total": 1, "failed": 0, "skipped": 0,
         "cancelled": 1, "bytes": 0, "durationMs": 300, "zipName": ""},
    ]
    def e_history_filter():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_zh(page)  # 先建立 file:// 源，localStorage 才可写
            seed_history(page, seed)
            page.click('#historyBtn')
            page.wait_for_selector('#historyPanel:not([hidden])', timeout=5000)
            record('E-filter-bar-visible', page.is_visible('#historyFilter') and page.is_visible('#historySearch'),
                   'filter+search visible')
            def row_ids():
                return page.eval_on_selector_all('#historyList .history-delete-btn', 'e=>e.map(x=>x.getAttribute("data-id"))')
            page.wait_for_function("() => document.querySelectorAll('#historyList .history-item').length === 4", timeout=5000)
            record('E-seed-4', len(row_ids()) == 4, f'ids={row_ids()}')
            page.select_option('#historyFilter', 'success')
            page.wait_for_function("() => document.querySelectorAll('#historyList .history-item').length === 2", timeout=5000)
            record('E-filter-success', sorted(row_ids()) == ['h1', 'h3'], f'ids={row_ids()}')
            page.select_option('#historyFilter', 'failed')
            page.wait_for_function("() => document.querySelectorAll('#historyList .history-item').length === 1", timeout=5000)
            record('E-filter-failed', row_ids() == ['h2'], f'ids={row_ids()}')
            page.select_option('#historyFilter', 'cancelled')
            page.wait_for_function("() => document.querySelectorAll('#historyList .history-item').length === 1", timeout=5000)
            record('E-filter-cancelled', row_ids() == ['h4'], f'ids={row_ids()}')
            page.select_option('#historyFilter', 'all')
            page.wait_for_function("() => document.querySelectorAll('#historyList .history-item').length === 4", timeout=5000)
            record('E-filter-all', len(row_ids()) == 4, f'ids={row_ids()}')
            page.fill('#historySearch', 'v1.26.0')
            page.wait_for_function("() => document.querySelectorAll('#historyList .history-item').length === 1", timeout=5000)
            record('E-search-version', row_ids() == ['h2'], f'ids={row_ids()}')
            page.fill('#historySearch', 'out')
            page.wait_for_function("() => document.querySelectorAll('#historyList .history-item').length === 2", timeout=5000)
            record('E-search-zip', sorted(row_ids()) == ['h1', 'h3'], f'ids={row_ids()}')
            page.fill('#historySearch', 'zzz-no-match-xyz')
            page.wait_for_function("() => document.querySelectorAll('#historyList .history-item').length === 0", timeout=5000)
            empty_txt = (page.text_content('#historyList .history-empty') or '').strip()
            record('E-search-empty-state', '没有符合' in empty_txt, f'empty={empty_txt[:40]!r}')
            page.fill('#historySearch', '')
            page.select_option('#historyFilter', 'all')
            page.wait_for_function("() => document.querySelectorAll('#historyList .history-item').length === 4", timeout=5000)
            record('E-reset-restore', len(row_ids()) == 4, f'ids={row_ids()}')
            record('E-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('E-history-filter-search', e_history_filter)

    # ---------- Y 英文文案 ----------
    def y_bilingual():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_en(page)
            all_opt = (page.text_content('#historyFilter option[value="all"]') or '').strip()
            record('Y-en-filter-all', all_opt == 'All statuses', f'{all_opt!r}')
            ph = page.get_attribute('#historySearch', 'placeholder') or ''
            record('Y-en-search-placeholder', 'Search' in ph, f'{ph!r}')
            upload(page, [s1]); set_none(page); run_and_wait(page, 1)
            page.click('#resultList .result-row:first-child .js-result-detail')
            page.wait_for_selector('#resultDetailModal:not([hidden])', timeout=10000)
            dl_txt = (page.text_content('#detailDownloadBtn') or '').strip()
            record('Y-en-detail-download', 'Download this result' in dl_txt, f'{dl_txt!r}')
            record('Y-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('Y-bilingual', y_bilingual)

    browser.close()

print("\n==== SUMMARY ====")
passed = sum(1 for r in results if r['ok'])
for r in results:
    print(f"[{'PASS' if r['ok'] else 'FAIL'}] {r['case']} {r['detail']}")
print(f"\n{passed}/{len(results)} passed")
sys.exit(0 if passed == len(results) else 1)
