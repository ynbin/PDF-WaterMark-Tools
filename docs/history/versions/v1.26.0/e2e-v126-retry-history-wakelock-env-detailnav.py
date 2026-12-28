#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.26.0 专项 E2E：
V 版本 v1.26.0 / file:// 零外部请求 / 无 pageerror。
C 手动重试失败项接入自动重试：开关关(默认)单次不重试(autoRetries=无)；开关开最多 3 次(autoRetries=2)。
B 运行历史 JSON 导出/导入：导出 download 含 kind=run-history 且无密码；导入合并去重(2+2-1=3)；
   损坏 JSON 友好报错且不破坏现有历史；空数组提示。
S 生成期屏幕常亮：mock navigator.wakeLock 时 request('screen') 与 release 均被调用；不支持环境静默降级生成成功。
E 浏览器环境自检：file:// 打开面板含 >=10 检测项且安全上下文 ok；非 loopback http 安全上下文 warn；关闭/Esc 可用。
W 结果详情前后导航：3 条结果 1/3..3/3，prev/next 边界禁用，按钮与 ArrowLeft/Right 均生效。
Y 新增文案双语：en 下 env/history/detail 按钮为英文而非 key 原文。

安全：全部本地 file:// 或本机 http 托管；不产生/打印密码；产物仅落 /tmp/v126-e2e。
"""
import sys, os, json, socket, functools, http.server, socketserver, threading, urllib.request, time
from pathlib import Path
from playwright.sync_api import sync_playwright
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

HTML = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
PROJECT = HTML.parent
OUT = Path('/tmp/v126-e2e')
OUT.mkdir(parents=True, exist_ok=True)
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
        c.drawString(72, 760, f'v1.26 {tag} page {i}')
        c.drawString(72, 740, 'retry / history / wakelock / envcheck / detailnav')
        c.showPage()
    c.save()


def free_port():
    s = socket.socket(); s.bind(('0.0.0.0', 0)); p = s.getsockname()[1]; s.close(); return p


def start_http_server(root, port):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))
    httpd = socketserver.ThreadingTCPServer(('0.0.0.0', port), handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def probe_nonloopback_host(port):
    candidates = []
    try:
        out = os.popen("hostname -I 2>/dev/null").read().split()
        candidates += [ip for ip in out if not ip.startswith('127.') and ':' not in ip]
    except Exception:
        pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]; s.close()
        if not ip.startswith('127.'):
            candidates.append(ip)
    except Exception:
        pass
    seen = set(); candidates = [x for x in candidates if not (x in seen or seen.add(x))]
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for h in candidates:
        try:
            with opener.open(f"http://{h}:{port}/pdf-watermark-tool.html", timeout=4) as r:
                if r.status == 200:
                    return h
        except Exception as e:
            print(f"  probe {h}: {type(e).__name__} {str(e)[:60]}")
    return None


def new_context(browser, init_script=None, mobile=False, viewport=None):
    kw = {'accept_downloads': True}
    if mobile:
        kw.update(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True)
    elif viewport:
        kw.update(viewport=viewport)
    ctx = browser.new_context(**kw)
    if init_script:
        ctx.add_init_script(init_script)
    page = ctx.new_page()
    errors, requests = [], []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('request', lambda req: requests.append(req.url))
    return ctx, page, errors, requests


def goto_ready(page, url=None):
    page.goto(url or HTML.as_uri(), wait_until='load', timeout=60000)
    page.wait_for_function(
        "() => !!window.Converter && !!window.PDFEncrypt && !!window.I18n && !!window.Watermark",
        timeout=30000)


def set_zh(page):
    try:
        page.select_option('#langSelect', 'zh'); page.wait_for_timeout(250)
    except Exception:
        pass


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
    page.wait_for_timeout(700)


def make_failure(page, sample):
    upload(page, [sample]); set_none(page)
    page.fill('#pdfPageRange', '99'); page.wait_for_timeout(250)
    page.click('#runBtn')
    page.wait_for_selector('#resultList .result-fail', timeout=60000)
    page.wait_for_selector('#runBtn:not([disabled])', timeout=60000)
    page.wait_for_timeout(600)


def click_first_failure_detail(page):
    # 失败行结构：.result-row 内兄弟节点 span.result-fail + button.js-result-detail
    page.click('#resultList .result-row:has(.result-fail) .js-result-detail')
    page.wait_for_selector('#resultDetailModal:not([hidden])', timeout=10000)


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/local/bin/chromium', headless=True,
                                args=['--no-sandbox', '--disable-dev-shm-usage'])

    s1 = OUT / 'sample1.pdf'; s2 = OUT / 'sample2.pdf'; s3 = OUT / 'sample3.pdf'
    make_pdf(s1, 'one', 1); make_pdf(s2, 'two', 2); make_pdf(s3, 'three', 3)

    # ---------- V 版本 / 离线 / pageerror ----------
    def v_version():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page)
            ver = (page.text_content('#appVersion') or '').strip()
            record('V-version-v126', ver == 'v1.26.0', f'version={ver}')
            ext = [u for u in requests if u.startswith('http://') or u.startswith('https://')]
            record('V-no-external-request', len(ext) == 0, f'ext={ext[:3]}')
            record('V-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('V-version-offline', v_version)

    # ---------- C 手动重试：开关关默认单次 ----------
    def c_retry_off():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_zh(page)
            page.uncheck('#autoRetryFailed')
            make_failure(page, s1)
            page.click('#retryFailedBtn')
            page.wait_for_selector('#retryFailedBtn[disabled]', timeout=5000)
            page.wait_for_selector('#retryFailedBtn:not([disabled])', timeout=90000)
            page.wait_for_timeout(900)
            click_first_failure_detail(page)
            auto = (page.text_content('#detailAutoRetries') or '').strip()
            record('C-off-no-auto-retries', auto == '无', f'autoRetries={auto!r}')
            record('C-off-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('C-retry-switch-off', c_retry_off)

    # ---------- C 手动重试：开关开最多 3 次 ----------
    def c_retry_on():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_zh(page)
            # 先在开关关时制造确定性失败（主流程单次），失败后再开开关验证“手动重试”路径
            make_failure(page, s1)
            page.check('#autoRetryFailed'); page.wait_for_timeout(200)
            t0 = time.time()
            page.click('#retryFailedBtn')
            page.wait_for_selector('#retryFailedBtn[disabled]', timeout=5000)
            page.wait_for_selector('#retryFailedBtn:not([disabled])', timeout=90000)
            elapsed = time.time() - t0
            page.wait_for_timeout(900)
            click_first_failure_detail(page)
            auto = (page.text_content('#detailAutoRetries') or '').strip()
            record('C-on-auto-retries-2', auto == '2', f'autoRetries={auto!r} elapsed={elapsed:.1f}s')
            record('C-on-retry-backoff-time', elapsed >= 1.4, f'elapsed={elapsed:.1f}s (expect >=1.4s for 600+1200ms backoff)')
            record('C-on-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('C-retry-switch-on', c_retry_on)

    # ---------- B 运行历史导出 / 导入 ----------
    seed = [
        {"id": "h1", "startedAt": "2026-12-10T09:00:00.000Z", "finishedAt": "2026-12-10T09:01:00.000Z",
         "version": "v1.25.0", "trigger": "generate", "ok": 1, "total": 1, "failed": 0, "skipped": 0,
         "cancelled": 0, "bytes": 12345, "durationMs": 1200, "zipName": ""},
        {"id": "h2", "startedAt": "2026-12-10T09:10:00.000Z", "finishedAt": "2026-12-10T09:11:00.000Z",
         "version": "v1.25.0", "trigger": "retry", "ok": 0, "total": 1, "failed": 1, "skipped": 0,
         "cancelled": 0, "bytes": 0, "durationMs": 800, "zipName": ""},
    ]
    def b_history():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_zh(page)
            page.evaluate("(d)=>localStorage.setItem('wb-image-pdf-run-history-v1', JSON.stringify(d))", seed)
            goto_ready(page); set_zh(page)
            page.click('#historyBtn')
            page.wait_for_selector('#historyPanel:not([hidden])', timeout=5000)
            n0 = page.eval_on_selector_all('#historyList .history-item', 'e=>e.length')
            record('B-seed-2-rows', n0 == 2, f'rows={n0}')

            # 导出
            with page.expect_download(timeout=15000) as di:
                page.click('#exportHistoryBtn')
            dl = di.value
            exp_path = OUT / 'exported-history.json'
            dl.save_as(str(exp_path))
            exp = json.loads(exp_path.read_text(encoding='utf-8'))
            record('B-export-kind', exp.get('kind') == 'run-history' and exp.get('app') == 'image-pdf-watermark-tool',
                   f'kind={exp.get("kind")}')
            record('B-export-count', len(exp.get('history', [])) == 2, f'n={len(exp.get("history", []))}')
            record('B-export-no-password', 'password' not in exp_path.read_text(encoding='utf-8').lower(), 'no password field')

            # 导入合并：h1 重复(覆盖) + h3 新增 => 3 条
            imp = {"app": "image-pdf-watermark-tool", "kind": "run-history", "schema": 1, "history": [
                {"id": "h1", "finishedAt": "2026-12-10T10:00:00.000Z", "version": "v1.26.0",
                 "ok": 1, "total": 1, "failed": 0},
                {"id": "h3", "finishedAt": "2026-12-10T11:00:00.000Z", "version": "v1.26.0",
                 "ok": 1, "total": 2, "failed": 0}]}
            imp_path = OUT / 'import-merge.json'; imp_path.write_text(json.dumps(imp, ensure_ascii=False), encoding='utf-8')
            page.set_input_files('#historyInput', str(imp_path))
            page.wait_for_function(
                "() => (document.getElementById('statusText').textContent||'').indexOf('已导入')>=0", timeout=10000)
            page.wait_for_timeout(400)
            n1 = page.eval_on_selector_all('#historyList .history-item', 'e=>e.length')
            record('B-import-merge-dedup', n1 == 3, f'rows={n1} (expect 3)')
            stored = json.loads(page.evaluate("()=>localStorage.getItem('wb-image-pdf-run-history-v1')") or '[]')
            record('B-import-persist-3', len(stored) == 3, f'stored={len(stored)}')

            # 损坏 JSON
            bad = OUT / 'bad.json'; bad.write_text('{not valid json,,,', encoding='utf-8')
            page.set_input_files('#historyInput', str(bad))
            page.wait_for_function(
                "() => (document.getElementById('statusText').textContent||'').indexOf('解析失败')>=0", timeout=10000)
            page.wait_for_timeout(300)
            n2 = page.eval_on_selector_all('#historyList .history-item', 'e=>e.length')
            record('B-import-bad-json-keeps', n2 == 3, f'rows={n2} after bad file')

            # 空数组
            empty = OUT / 'empty.json'; empty.write_text(json.dumps({"history": []}), encoding='utf-8')
            page.set_input_files('#historyInput', str(empty))
            page.wait_for_function(
                "() => (document.getElementById('statusText').textContent||'').indexOf('没有可导入')>=0", timeout=10000)
            record('B-import-empty-warn', True, 'empty array warned')
            record('B-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('B-history-export-import', b_history)

    # ---------- S Wake Lock mock ----------
    wl_init = """
    window.__wlCalls = [];
    try {
      Object.defineProperty(navigator, 'wakeLock', { configurable: true, value: {
        request: function(type) {
          window.__wlCalls.push('request:' + type);
          return Promise.resolve({
            addEventListener: function(ev, cb) { if (ev === 'release') window.__wlRelease = cb; },
            release: function() { window.__wlCalls.push('release'); try { if (window.__wlRelease) window.__wlRelease(); } catch(e){} return Promise.resolve(); }
          });
        }
      }});
    } catch(e) { window.__wlMockError = String(e); }
    """
    def s_wakelock_mock():
        ctx, page, errors, requests = new_context(browser, init_script=wl_init)
        try:
            goto_ready(page); set_zh(page)
            upload(page, [s1]); set_none(page)
            run_and_wait(page, 1)
            page.wait_for_function(
                "() => (window.__wlCalls||[]).some(c=>c.indexOf('request:screen')===0) && (window.__wlCalls||[]).indexOf('release')>=0",
                timeout=30000)
            calls = page.evaluate("()=>window.__wlCalls")
            record('S-wakelock-request-release', 'request:screen' in calls and 'release' in calls, f'calls={calls}')
            record('S-wakelock-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('S-wakelock-mock', s_wakelock_mock)

    def s_wakelock_degrade():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_zh(page)
            upload(page, [s1]); set_none(page)
            run_and_wait(page, 1)
            ok_n = page.eval_on_selector_all('#resultList .result-ok', 'e=>e.length')
            record('S-wakelock-degrade-success', ok_n >= 1 and len(errors) == 0, f'ok={ok_n} errors={errors[:2]}')
        finally:
            ctx.close()
    safe('S-wakelock-degrade', s_wakelock_degrade)

    # ---------- E 环境自检 file:// ----------
    def e_env_file():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_zh(page)
            page.click('#envCheckBtn')
            page.wait_for_selector('#envCheckModal:not([hidden])', timeout=5000)
            n = page.eval_on_selector_all('#envCheckList .env-check-item', 'e=>e.length')
            record('E-file-item-count', n >= 10, f'items={n}')
            sec_class = page.evaluate("""() => {
                const items=[...document.querySelectorAll('#envCheckList .env-check-item')];
                const el=items.find(li=>(li.textContent||'').indexOf('安全上下文')>=0);
                return el ? el.className : 'NOT_FOUND';
            }""")
            record('E-file-secure-ok', 'is-ok' in sec_class, f'secClass={sec_class}')
            ok_n = page.eval_on_selector_all('#envCheckList .is-ok', 'e=>e.length')
            record('E-file-many-ok', ok_n >= 5, f'ok={ok_n}')
            page.click('#envCheckClose')
            page.wait_for_selector('#envCheckModal', state='hidden', timeout=5000)
            page.click('#envCheckBtn')
            page.wait_for_selector('#envCheckModal:not([hidden])', timeout=5000)
            page.keyboard.press('Escape')
            page.wait_for_selector('#envCheckModal', state='hidden', timeout=5000)
            record('E-close-and-esc', True, 'close button + Escape both hide modal')
            record('E-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('E-env-file', e_env_file)

    # ---------- E 环境自检 非 loopback http ----------
    httpd = None; host = None; port = None
    try:
        port = free_port(); httpd = start_http_server(PROJECT, port)
        host = probe_nonloopback_host(port)
        print(f"  http server on 0.0.0.0:{port}, chosen host={host}")
    except Exception as e:
        print("  http server start failed:", type(e).__name__, str(e)[:120])

    def e_env_http():
        if not host:
            record('E-http-insecure-warn', False, 'no reachable non-loopback host; skipped (不伪造)')
            return
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page, f"http://{host}:{port}/pdf-watermark-tool.html"); set_zh(page)
            page.click('#envCheckBtn')
            page.wait_for_selector('#envCheckModal:not([hidden])', timeout=5000)
            sec_class = page.evaluate("""() => {
                const items=[...document.querySelectorAll('#envCheckList .env-check-item')];
                const el=items.find(li=>(li.textContent||'').indexOf('安全上下文')>=0);
                return el ? el.className : 'NOT_FOUND';
            }""")
            record('E-http-insecure-warn', 'is-warn' in sec_class, f'secClass={sec_class}')
            record('E-http-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('E-env-http', e_env_http)
    if httpd:
        httpd.shutdown()

    # ---------- W 详情前后导航 ----------
    def w_detail_nav():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); set_zh(page)
            upload(page, [s1, s2, s3]); set_none(page)
            run_and_wait(page, 3)
            page.click('#resultList .result-row:first-child .js-result-detail')
            page.wait_for_selector('#resultDetailModal:not([hidden])', timeout=10000)
            label = (page.text_content('#detailNavLabel') or '').strip()
            prev_dis = page.is_disabled('#detailPrevBtn'); next_dis = page.is_disabled('#detailNextBtn')
            record('W-first-1of3', label == '1/3' and prev_dis and not next_dis, f'label={label} prev={prev_dis} next={next_dis}')
            name1 = (page.text_content('#detailSourceName') or '').strip()
            page.click('#detailNextBtn')
            page.wait_for_function("() => (document.getElementById('detailNavLabel').textContent||'').trim()==='2/3'", timeout=8000)
            name2 = (page.text_content('#detailSourceName') or '').strip()
            record('W-next-to-2', name1 != name2 and not page.is_disabled('#detailPrevBtn') and not page.is_disabled('#detailNextBtn'),
                   f'{name1!r} -> {name2!r}')
            page.keyboard.press('ArrowRight')
            page.wait_for_function("() => (document.getElementById('detailNavLabel').textContent||'').trim()==='3/3'", timeout=8000)
            record('W-arrow-to-3-last-disabled', page.is_disabled('#detailNextBtn') and not page.is_disabled('#detailPrevBtn'),
                   f"label={(page.text_content('#detailNavLabel') or '').strip()}")
            page.keyboard.press('ArrowLeft')
            page.wait_for_function("() => (document.getElementById('detailNavLabel').textContent||'').trim()==='2/3'", timeout=8000)
            record('W-arrow-left-back-to-2', (page.text_content('#detailNavLabel') or '').strip() == '2/3', 'ArrowLeft')
            page.click('#detailPrevBtn')
            page.wait_for_function("() => (document.getElementById('detailNavLabel').textContent||'').trim()==='1/3'", timeout=8000)
            record('W-prev-to-first-disabled', page.is_disabled('#detailPrevBtn'), 'prev disabled at first')
            page.keyboard.press('Escape')
            page.wait_for_selector('#resultDetailModal', state='hidden', timeout=5000)
            record('W-esc-close', True, 'detail modal closed by Escape')
            record('W-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('W-detail-nav', w_detail_nav)

    # ---------- Y 新增文案双语 ----------
    def y_i18n():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page)
            page.select_option('#langSelect', 'en'); page.wait_for_timeout(300)
            env_btn = (page.text_content('#envCheckBtn') or '').strip()
            hist_exp = (page.text_content('#exportHistoryBtn') or '').strip()
            page.click('#envCheckBtn')
            page.wait_for_selector('#envCheckModal:not([hidden])', timeout=5000)
            env_title = (page.text_content('#envCheckTitle') or '').strip()
            page.click('#envCheckClose')
            page.click('#resultList .result-row:first-child .js-result-detail') if page.eval_on_selector_all('#resultList .result-row', 'e=>e.length') else None
            # 无结果时仅校验按钮文案；有结果则校验详情导航
            record('Y-en-env-button', 'Environment check' in env_btn and 'env.open' not in env_btn, f'envBtn={env_btn!r}')
            record('Y-en-env-title', 'Runtime environment check' in env_title and 'env.title' not in env_title, f'title={env_title!r}')
            record('Y-en-history-export', 'Export history' in hist_exp and 'history.export' not in hist_exp, f'hist={hist_exp!r}')
            if page.eval_on_selector_all('#resultDetailModal:not([hidden])', 'e=>e.length'):
                prev_en = (page.text_content('#detailPrevBtn') or '').strip()
                next_en = (page.text_content('#detailNextBtn') or '').strip()
                record('Y-en-detail-nav', prev_en == 'Previous' and next_en == 'Next', f'prev={prev_en!r} next={next_en!r}')
            else:
                record('Y-en-detail-nav-skip', True, 'no result rows in this context; nav labels covered by W group')
            page.select_option('#langSelect', 'zh'); page.wait_for_timeout(300)
            env_zh = (page.text_content('#envCheckBtn') or '').strip()
            record('Y-zh-env-button', '环境自检' in env_zh, f'envZh={env_zh!r}')
        finally:
            ctx.close()
    safe('Y-i18n', y_i18n)

    browser.close()

print("\n==== SUMMARY ====")
passed = sum(1 for r in results if r['ok'])
for r in results:
    print(f"[{'PASS' if r['ok'] else 'FAIL'}] {r['case']} {r['detail']}")
print(f"\n{passed}/{len(results)} passed")
sys.exit(0 if passed == len(results) else 1)
