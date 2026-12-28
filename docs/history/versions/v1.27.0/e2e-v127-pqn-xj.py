#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.27.0 专项 E2E（第二周期第6次触发）：
P 运行历史单条删除 + 历史 CSV 导出（含空历史提示）。
Q 结果详情一键复制 SHA-256 / 输出文件名（stub clipboard 确定性校验）。
N 配置导入预览闸门：合法配置确认前不改设置、确认后生效；取消不改；非法 schema 禁用确认；Esc 关闭。
X 队列批量清理已成功源文件：清队列条目但保留结果；空队列友好提示。
J 水印预览当前页导出 PNG：下载文件为合法 PNG；无预览时友好提示。
V 版本 v1.27.0 / file:// 零外部请求 / 无 pageerror；Y 新增按钮英文文案。
安全：全部本地 file://；不产生/打印密码；产物仅落 /tmp/v127-e2e。
"""
import sys, os, json, socket, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

HTML = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
OUT = Path('/tmp/v127-e2e'); OUT.mkdir(parents=True, exist_ok=True)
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
        c.drawString(72, 760, f'v1.27 {tag} page {i}')
        c.drawString(72, 740, 'history-csv / detail-copy / config-preview / queue-clean / preview-png')
        c.showPage()
    c.save()

def new_context(browser, init_script=None):
    ctx = browser.new_context(accept_downloads=True)
    if init_script: ctx.add_init_script(init_script)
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

def wait_status(page, substr, timeout=10000):
    page.wait_for_function(
        "([s]) => (document.getElementById('statusText').textContent||'').indexOf(s)>=0",
        arg=[substr], timeout=timeout)

def seed_history(page, records):
    page.evaluate("(d)=>localStorage.setItem('wb-image-pdf-run-history-v1', JSON.stringify(d))", records)
    goto_ready(page); set_zh(page)

CLIP_STUB = """
window.__copied = [];
try {
  Object.defineProperty(navigator, 'clipboard', { configurable: true, value: {
    writeText: function(t){ window.__copied.push(String(t)); return Promise.resolve(); },
    readText: function(){ return Promise.resolve(window.__copied[window.__copied.length-1] || ''); }
  }});
} catch(e){ window.__clipErr = String(e); }
"""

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
            record('V-version-v127', ver == 'v1.27.0', f'version={ver}')
            ext = [u for u in requests if u.startswith('http://') or u.startswith('https://')]
            record('V-no-external-request', len(ext) == 0, f'ext={ext[:3]}')
            record('V-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally: ctx.close()
    safe('V-version-offline', v_version)

    # ---------- P 历史删除 + CSV ----------
    seed = [
        {"id": "h1", "startedAt": "2026-12-11T09:00:00.000Z", "finishedAt": "2026-12-11T09:01:00.000Z",
         "version": "v1.27.0", "trigger": "generate", "ok": 1, "total": 1, "failed": 0, "skipped": 0,
         "cancelled": 0, "bytes": 12345, "durationMs": 1200, "zipName": ""},
        {"id": "h2", "startedAt": "2026-12-11T09:10:00.000Z", "finishedAt": "2026-12-11T09:11:00.000Z",
         "version": "v1.26.0", "trigger": "retry", "ok": 0, "total": 1, "failed": 1, "skipped": 0,
         "cancelled": 0, "bytes": 0, "durationMs": 800, "zipName": ""},
        {"id": "h3", "startedAt": "2026-12-11T09:20:00.000Z", "finishedAt": "2026-12-11T09:21:00.000Z",
         "version": "v1.27.0", "trigger": "generate", "ok": 1, "total": 2, "failed": 0, "skipped": 0,
         "cancelled": 0, "bytes": 23456, "durationMs": 1500, "zipName": "out.zip"},
    ]
    def p_history():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_zh(page)
            seed_history(page, seed)
            page.click('#historyBtn')
            page.wait_for_selector('#historyPanel:not([hidden])', timeout=5000)
            n0 = page.eval_on_selector_all('#historyList .history-item', 'e=>e.length')
            del_btns = page.eval_on_selector_all('#historyList .history-delete-btn', 'e=>e.length')
            record('P-seed-3-rows', n0 == 3, f'rows={n0}')
            record('P-delete-buttons', del_btns == 3, f'btns={del_btns}')
            page.evaluate("()=>{window.confirm=()=>true;}")
            page.click('#historyList .history-delete-btn[data-id="h2"]')
            page.wait_for_function("() => document.querySelectorAll('#historyList .history-item').length === 2", timeout=8000)
            ids = page.evaluate("()=>JSON.parse(localStorage.getItem('wb-image-pdf-run-history-v1')||'[]').map(x=>x.id)")
            record('P-delete-persist', ids == ['h1', 'h3'], f'ids={ids}')
            with page.expect_download(timeout=15000) as di:
                page.click('#exportHistoryCsvBtn')
            dl = di.value; csv_path = OUT / 'history.csv'; dl.save_as(str(csv_path))
            raw = csv_path.read_bytes()
            text = raw.decode('utf-8-sig')
            lines = [ln for ln in text.splitlines() if ln.strip()]
            record('P-csv-bom-header', raw[:3] == b'\xef\xbb\xbf' and '时间' in lines[0] and '版本' in lines[0],
                   f'head={lines[0][:60]!r}')
            record('P-csv-2-data-rows', len(lines) == 3, f'lines={len(lines)} (header+2)')
            record('P-csv-excludes-deleted', 'v1.26.0' not in text and 'v1.27.0' in text, 'h2 version absent, h1/h3 present')
            record('P-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally: ctx.close()
    safe('P-history-delete-csv', p_history)

    def p_csv_empty():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_zh(page)
            seed_history(page, [])
            page.click('#historyBtn')
            page.wait_for_selector('#historyPanel:not([hidden])', timeout=5000)
            page.click('#exportHistoryCsvBtn')
            wait_status(page, '暂无运行历史')
            record('P-csv-empty-warn', True, 'empty history warned')
            record('P-empty-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally: ctx.close()
    safe('P-csv-empty', p_csv_empty)

    # ---------- Q 详情复制 ----------
    def q_detail_copy():
        ctx, page, errors, requests = new_context(browser, init_script=CLIP_STUB)
        try:
            goto_ready(page); set_zh(page)
            upload(page, [s1]); set_none(page); run_and_wait(page, 1)
            page.click('#resultList .result-row:first-child .js-result-detail')
            page.wait_for_selector('#resultDetailModal:not([hidden])', timeout=10000)
            name = (page.text_content('#detailOutputNameText') or '').strip()
            sha = (page.text_content('#detailSha256') or '').strip()
            record('Q-detail-name-shown', bool(name), f'name={name[:60]!r}')
            record('Q-detail-sha64', len(sha) == 64 and all(c in '0123456789abcdef' for c in sha), f'sha={sha[:16]}...')
            page.click('#detailCopyNameBtn')
            page.wait_for_function("() => (window.__copied||[]).length >= 1", timeout=5000)
            copied_name = page.evaluate("()=>window.__copied[window.__copied.length-1]")
            record('Q-copy-name', copied_name == name, f'copied={copied_name[:60]!r}')
            page.click('#detailCopyShaBtn')
            page.wait_for_function("() => (window.__copied||[]).length >= 2", timeout=5000)
            copied_sha = page.evaluate("()=>window.__copied[window.__copied.length-1]")
            record('Q-copy-sha', copied_sha == sha, f'copied={copied_sha[:16]}...')
            record('Q-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally: ctx.close()
    safe('Q-detail-copy', q_detail_copy)

    # ---------- N 配置预览闸门 ----------
    def valid_config(dpi, app='image-pdf-watermark-tool', schema=1):
        return {
            "app": app, "schema": schema, "language": "zh", "dpi": dpi,
            "watermark": {"preset": "custom", "settings": {
                "text": "机密", "fontSize": 4, "spacing": 32, "opacity": 0.18,
                "angle": 45, "color": "#1F5FA8", "layout": "tile"}},
            "naming": {"pdfTemplate": "{name}_wm", "zipTemplate": "{name}_watermarked",
                       "preset": "custom", "conflictStrategy": "rename", "zipFlat": False},
            "customWatermarkPresets": []
        }
    def n_config_preview():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_zh(page)
            dpi_before = page.eval_on_selector('#dpi', 'e=>e.value')
            cfg = OUT / 'cfg-valid.json'; cfg.write_text(json.dumps(valid_config('300'), ensure_ascii=False), encoding='utf-8')
            page.set_input_files('#configInput', str(cfg))
            page.wait_for_selector('#configPreviewModal:not([hidden])', timeout=8000)
            items = page.eval_on_selector_all('#configPreviewBody .config-preview-item', 'e=>e.length')
            confirm_disabled = page.is_disabled('#configPreviewConfirm')
            dpi_while = page.eval_on_selector('#dpi', 'e=>e.value')
            record('N-preview-rows', items >= 5, f'items={items}')
            record('N-preview-confirm-enabled', not confirm_disabled, f'disabled={confirm_disabled}')
            record('N-preview-no-apply-before-confirm', dpi_while == dpi_before, f'dpi {dpi_before}->{dpi_while}')
            page.click('#configPreviewConfirm')
            page.wait_for_selector('#configPreviewModal', state='hidden', timeout=5000)
            dpi_after = page.eval_on_selector('#dpi', 'e=>e.value')
            record('N-confirm-applies-dpi', dpi_after == '300', f'dpi={dpi_after}')

            # 取消不改
            cfg2 = OUT / 'cfg-cancel.json'; cfg2.write_text(json.dumps(valid_config('150'), ensure_ascii=False), encoding='utf-8')
            page.set_input_files('#configInput', str(cfg2))
            page.wait_for_selector('#configPreviewModal:not([hidden])', timeout=8000)
            page.click('#configPreviewCancel')
            page.wait_for_selector('#configPreviewModal', state='hidden', timeout=5000)
            dpi_cancel = page.eval_on_selector('#dpi', 'e=>e.value')
            record('N-cancel-no-apply', dpi_cancel == '300', f'dpi={dpi_cancel}')

            # 非法 schema 禁用确认 + Esc 关闭
            bad = OUT / 'cfg-bad.json'; bad.write_text(json.dumps(valid_config('200', app='wrong-app'), ensure_ascii=False), encoding='utf-8')
            page.set_input_files('#configInput', str(bad))
            page.wait_for_selector('#configPreviewModal:not([hidden])', timeout=8000)
            bad_disabled = page.is_disabled('#configPreviewConfirm')
            record('N-invalid-confirm-disabled', bad_disabled, f'disabled={bad_disabled}')
            page.keyboard.press('Escape')
            page.wait_for_selector('#configPreviewModal', state='hidden', timeout=5000)
            record('N-esc-close', True, 'Esc closes preview')
            record('N-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally: ctx.close()
    safe('N-config-preview-gate', n_config_preview)

    # ---------- X 队列清理 ----------
    def x_clean_queue():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_zh(page)
            upload(page, [s1, s2]); set_none(page); run_and_wait(page, 2)
            ok_before = page.eval_on_selector_all('#resultList .result-ok', 'e=>e.length')
            q_before = page.eval_on_selector_all('#fileList .file-item', 'e=>e.length')
            record('X-precondition-2-results', ok_before >= 2 and q_before >= 2, f'ok={ok_before} queue={q_before}')
            page.evaluate("()=>{window.confirm=()=>true;}")
            page.click('#cleanDoneFilesBtn')
            page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 0", timeout=10000)
            ok_after = page.eval_on_selector_all('#resultList .result-ok', 'e=>e.length')
            record('X-queue-cleared', True, 'file list emptied')
            record('X-results-kept', ok_after >= 2, f'ok={ok_after}')
            wait_status(page, '已从队列移除')
            record('X-status-success', True, 'success status shown')
            record('X-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally: ctx.close()
    safe('X-clean-queue', x_clean_queue)

    def x_clean_empty():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_zh(page)
            page.click('#cleanDoneFilesBtn')
            wait_status(page, '没有可清理')
            record('X-empty-warn', True, 'empty queue warned')
            record('X-empty-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally: ctx.close()
    safe('X-clean-empty', x_clean_empty)

    # ---------- J 预览导出 PNG ----------
    def j_export_png():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_zh(page)
            upload(page, [s1])
            page.wait_for_selector('#previewStage canvas', timeout=30000)
            with page.expect_download(timeout=20000) as di:
                page.click('#previewExportPngBtn')
            dl = di.value; png_path = OUT / 'preview.png'; dl.save_as(str(png_path))
            head = png_path.read_bytes()[:8]
            record('J-download-png-magic', head == b'\x89PNG\r\n\x1a\n', f'head={head!r}')
            record('J-download-name', dl.suggested_filename.startswith('watermark-preview_') and dl.suggested_filename.endswith('.png'),
                   f'name={dl.suggested_filename}')
            record('J-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally: ctx.close()
    safe('J-export-png', j_export_png)

    def j_export_empty():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_zh(page)
            # 无文件时 #previewControls 为 hidden，真实用户不可点；用 JS 派发点击验证函数守卫
            page.evaluate("()=>document.getElementById('previewExportPngBtn').click()")
            wait_status(page, '暂无预览图')
            record('J-empty-warn', True, 'no preview warned (defensive guard via JS dispatch)')
            record('J-empty-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally: ctx.close()
    safe('J-export-empty', j_export_empty)

    # ---------- Y 新增按钮英文 ----------
    def y_bilingual():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page)
            page.select_option('#langSelect', 'en'); page.wait_for_timeout(300)
            csv_btn = (page.text_content('#exportHistoryCsvBtn') or '').strip()
            clean_btn = (page.text_content('#cleanDoneFilesBtn') or '').strip()
            png_btn = (page.text_content('#previewExportPngBtn') or '').strip()
            record('Y-en-history-csv', 'CSV' in csv_btn and 'history.exportCsv' not in csv_btn, f'{csv_btn!r}')
            record('Y-en-clean-done', 'Clean finished' in clean_btn and 'file.cleanDone' not in clean_btn, f'{clean_btn!r}')
            record('Y-en-preview-png', 'Export preview PNG' in png_btn and 'preview.exportPng' not in png_btn, f'{png_btn!r}')
            record('Y-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally: ctx.close()
    safe('Y-bilingual', y_bilingual)

    browser.close()

print("\n==== SUMMARY ====")
passed = sum(1 for r in results if r['ok'])
for r in results:
    print(f"[{'PASS' if r['ok'] else 'FAIL'}] {r['case']} {r['detail']}")
print(f"\n{passed}/{len(results)} passed")
sys.exit(0 if passed == len(results) else 1)
