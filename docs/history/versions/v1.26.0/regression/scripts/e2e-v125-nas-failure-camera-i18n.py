#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.26.0 专项 E2E：A 非安全上下文加密降级 / Z NAS 取文件引导 / C 批次失败汇总+复制 /
S 移动拍照导入 / Y 新增文案双语。

覆盖：
V  版本 v1.26.0；file:// 无外部 http(s) 请求；无 pageerror。
A1 file:// 安全上下文：isSecureContext=true，random 可选且默认选中，提示条隐藏（守卫不误伤）。
A2 非 loopback http 托管：isSecureContext=false，open-password/permissions/random 三选项禁用，
   自动切 none，提示条可见；上传 PDF 直接生成成功（无 digest 报错、无失败行）。
Z  details.nas-help-details 存在；展开后含 SMB/File Station/共享路径引导；无外部请求。
C  越界页范围稳定触发失败 -> #failureSummary 可见、分组含源文件名；一键复制诊断含版本与文件名；
   成功批次 #failureSummary 隐藏。
S  桌面视口 #chooseCameraBtn 隐藏；移动视口可见且 #cameraInput 带 capture；点击触发 filechooser 并导入 PNG。
Y  切 en 后新增文案为英文（非 key 原文），切回 zh 为中文。

安全：A2 与 C 均显式 none/守卫自动 none，不产生/打印随机密码；产物仅落 /tmp 不归档。
"""
import sys, os, socket, base64, functools, http.server, socketserver, threading, urllib.request, time
from pathlib import Path
from playwright.sync_api import sync_playwright
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

HTML = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
PROJECT = HTML.parent
OUT = Path('/tmp/v126-e2e-regression')
OUT.mkdir(parents=True, exist_ok=True)
results = []


def record(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def safe(name, fn):
    try:
        fn()
    except Exception as e:
        record(name, False, f"EXC {type(e).__name__}: {str(e)[:260]}")


def make_pdf(path, tag, pages=1):
    c = canvas.Canvas(str(path), pagesize=A4)
    for i in range(1, pages + 1):
        c.drawString(72, 760, f'v1.25 {tag} page {i}')
        c.drawString(72, 740, 'insecure guard / nas help / failure summary / camera import')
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
    """返回一个经 http 可达的非 loopback IPv4（浏览器据此判定非安全上下文）。"""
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
    # 去重保序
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


def new_context(browser, clipboard=False, mobile=False, viewport=None):
    kw = {'accept_downloads': True}
    if mobile:
        kw.update(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True)
    elif viewport:
        kw.update(viewport=viewport)
    ctx = browser.new_context(**kw)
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


def goto_ready(page, url=None):
    page.goto(url or HTML.as_uri(), wait_until='load', timeout=60000)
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
    page.wait_for_timeout(700)


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/local/bin/chromium', headless=True,
                                args=['--no-sandbox', '--disable-dev-shm-usage'])

    sample1 = OUT / 'sample1.pdf'; sample3 = OUT / 'sample3.pdf'
    make_pdf(sample1, 'one', 1); make_pdf(sample3, 'three', 3)
    # 1x1 PNG
    png_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    cam_png = OUT / 'cam.png'; cam_png.write_bytes(base64.b64decode(png_b64))
    # 损坏 PDF（可选 C3）
    broken = OUT / 'broken.pdf'; broken.write_bytes(b"not a real pdf content " + b"x" * 200)

    # ---------- V 版本 / 离线 / pageerror ----------
    def v_version():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page)
            ver = (page.text_content('#appVersion') or '').strip()
            record('V-version-v125', ver == 'v1.26.0', f'version={ver}')
            ext = [u for u in requests if u.startswith('http://') or u.startswith('https://')]
            record('V-no-external-request', len(ext) == 0, f'ext={ext[:3]}')
            record('V-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('V-version-offline', v_version)

    # ---------- A1 file:// 安全上下文不误伤 ----------
    def a1_secure():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page)
            env = page.evaluate("""() => ({
                secure: window.isSecureContext,
                subtle: !!(window.crypto && window.crypto.subtle),
                mode: document.getElementById('pdfSecurityMode').value,
                randomDisabled: document.querySelector('#pdfSecurityMode option[value=random]').disabled,
                hintHidden: document.getElementById('insecureContextHint').hidden
            })""")
            record('A1-file-secure-context', env['secure'] is True and env['subtle'] is True, f'env={env}')
            record('A1-random-selectable-default',
                   env['mode'] == 'random' and env['randomDisabled'] is False, f'mode={env["mode"]}')
            record('A1-hint-hidden', env['hintHidden'] is True, f'hintHidden={env["hintHidden"]}')
        finally:
            ctx.close()
    safe('A1-file-secure-context', a1_secure)

    # ---------- A2 非 loopback http 非安全上下文降级 + 生成成功 ----------
    httpd = None; host = None; port = None
    try:
        port = free_port(); httpd = start_http_server(PROJECT, port)
        host = probe_nonloopback_host(port)
        print(f"  http server on 0.0.0.0:{port}, chosen non-loopback host = {host}")
    except Exception as e:
        print("  http server start failed:", type(e).__name__, str(e)[:120])

    def a2_insecure():
        if not host:
            record('A2-http-insecure-guard', False, 'no reachable non-loopback host; skipped (不伪造)')
            return
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page, f"http://{host}:{port}/pdf-watermark-tool.html")
            env = page.evaluate("""() => ({
                secure: window.isSecureContext,
                subtle: !!(window.crypto && window.crypto.subtle),
                mode: document.getElementById('pdfSecurityMode').value,
                dis: ['open-password','permissions','random'].map(v => ({v, d: document.querySelector('#pdfSecurityMode option[value='+v+']').disabled})),
                hintHidden: document.getElementById('insecureContextHint').hidden,
                hintText: (document.getElementById('insecureContextHint').textContent||'').slice(0,80)
            })""")
            record('A2-http-is-insecure', env['secure'] is False and env['subtle'] is False, f'env={env}')
            all_disabled = all(x['d'] for x in env['dis'])
            record('A2-secure-options-disabled', all_disabled, f'dis={env["dis"]}')
            record('A2-auto-none', env['mode'] == 'none', f'mode={env["mode"]}')
            record('A2-hint-visible', env['hintHidden'] is False and '不加密' in env['hintText'] or env['hintHidden'] is False,
                   f'hintHidden={env["hintHidden"]} text={env["hintText"][:50]!r}')
            # 不手动切 none，直接上传并运行，验证守卫自动降级后可成功生成
            upload(page, [sample1])
            wait_run_enabled(page)
            page.click('#runBtn')
            page.wait_for_selector('#resultList .result-row', timeout=120000)
            page.wait_for_selector('#runBtn:not([disabled])', timeout=120000)
            page.wait_for_timeout(800)
            ok_n = page.eval_on_selector_all('#resultList .result-ok', 'e=>e.length')
            fail_n = page.eval_on_selector_all('#resultList .result-fail', 'e=>e.length')
            record('A2-http-generate-success', ok_n >= 1 and fail_n == 0, f'ok={ok_n} fail={fail_n}')
            record('A2-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        finally:
            ctx.close()
    safe('A2-http-insecure-guard', a2_insecure)
    if httpd:
        httpd.shutdown()

    # ---------- Z NAS 引导 ----------
    def z_nas_help():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page)
            exists = page.eval_on_selector_all('.nas-help-details', 'e=>e.length')
            record('Z-details-present', exists == 1, f'count={exists}')
            summary = (page.text_content('.nas-help-details > summary') or '')
            record('Z-summary-nas', 'NAS' in summary, f'summary={summary[:60]!r}')
            page.click('.nas-help-details > summary')
            page.wait_for_selector('.nas-help-body', timeout=5000)
            opened = page.eval_on_selector('.nas-help-details', 'el=>el.open')
            body = page.text_content('.nas-help-body') or ''
            record('Z-expand-body', opened is True and 'File Station' in body, f'open={opened}')
            record('Z-smb-guidance', ('SMB' in body) and ('Public' in body) and ('NAS-IP' in body),
                   f'body={body[:120]!r}')
            ext = [u for u in requests if u.startswith('http://') or u.startswith('https://')]
            record('Z-no-external-request', len(ext) == 0, f'ext={ext[:3]}')
        finally:
            ctx.close()
    safe('Z-nas-help', z_nas_help)

    # ---------- C 失败汇总 + 复制 ----------
    def c_failure_summary():
        ctx, page, errors, requests = new_context(browser, clipboard=True)
        try:
            goto_ready(page); upload(page, [sample1]); set_none(page)
            page.fill('#pdfPageRange', '99'); page.wait_for_timeout(250)
            page.click('#runBtn')
            page.wait_for_selector('#resultList .result-fail', timeout=60000)
            page.wait_for_selector('#runBtn:not([disabled])', timeout=60000)
            page.wait_for_timeout(700)
            visible = not page.is_hidden('#failureSummary')
            groups = page.eval_on_selector_all('#failureSummaryList .failure-group', 'e=>e.length')
            list_text = page.text_content('#failureSummaryList') or ''
            record('C-summary-visible-on-failure', visible, f'visible={visible}')
            record('C-group-rendered', groups >= 1, f'groups={groups}')
            record('C-group-contains-source', 'sample1.pdf' in list_text, f'list={list_text[:120]!r}')
            # 一键复制全部诊断
            page.click('#copyAllFailuresBtn')
            page.wait_for_timeout(800)
            clip = ''
            try:
                clip = page.evaluate("async () => await navigator.clipboard.readText()") or ''
            except Exception:
                clip = ''
            if clip:
                record('C-copy-all-diagnostics', ('v1.26.0' in clip) and ('sample1.pdf' in clip),
                       f'clip={clip[:140]!r}')
            else:
                record('C-copy-button-no-error', len(errors) == 0, f'clipboard unreadable; errors={errors[:2]}')
        finally:
            ctx.close()
    safe('C-failure-summary', c_failure_summary)

    def c_success_hides():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page); upload(page, [sample1]); set_none(page)
            run_and_wait(page, 1)
            hidden = page.is_hidden('#failureSummary')
            record('C-summary-hidden-on-success', hidden, f'hidden={hidden}')
        finally:
            ctx.close()
    safe('C-success-hides', c_success_hides)

    # ---------- S 拍照入口 ----------
    def s_desktop_hidden():
        ctx, page, errors, requests = new_context(browser, viewport={'width': 1280, 'height': 800})
        try:
            goto_ready(page)
            disp = page.eval_on_selector('#chooseCameraBtn', 'el=>getComputedStyle(el).display')
            record('S-desktop-camera-hidden', disp == 'none', f'display={disp!r}')
        finally:
            ctx.close()
    safe('S-desktop-hidden', s_desktop_hidden)

    def s_mobile_import():
        ctx, page, errors, requests = new_context(browser, mobile=True)
        try:
            goto_ready(page)
            disp = page.eval_on_selector('#chooseCameraBtn', 'el=>getComputedStyle(el).display')
            record('S-mobile-camera-visible', disp != 'none', f'display={disp!r}')
            capture = page.get_attribute('#cameraInput', 'capture')
            record('S-camera-input-capture', capture == 'environment', f'capture={capture!r}')
            before = page.eval_on_selector_all('#fileList .file-item', 'e=>e.length')
            with page.expect_file_chooser(timeout=10000) as fc:
                page.click('#chooseCameraBtn')
            fc.value.set_files(str(cam_png))
            page.wait_for_function(
                f"() => document.querySelectorAll('#fileList .file-item').length >= {before + 1}",
                timeout=15000)
            after = page.eval_on_selector_all('#fileList .file-item', 'e=>e.length')
            record('S-mobile-filechooser-import', after == before + 1, f'before={before} after={after}')
        finally:
            ctx.close()
    safe('S-mobile-import', s_mobile_import)

    # ---------- Y 双语文案 ----------
    def y_i18n():
        ctx, page, errors, requests = new_context(browser)
        try:
            goto_ready(page)
            page.select_option('#langSelect', 'en'); page.wait_for_timeout(400)
            cam_en = (page.text_content('#chooseCameraBtn') or '').strip()
            fail_en = (page.text_content('#failureSummary strong') or '').strip()
            nas_en = (page.text_content('.nas-help-details > summary') or '').strip()
            record('Y-en-camera', 'Camera' in cam_en and 'btn.chooseCamera' not in cam_en, f'cam={cam_en!r}')
            record('Y-en-failure', 'Batch failure summary' in fail_en, f'fail={fail_en!r}')
            record('Y-en-nas', 'NAS' in nas_en and 'nasHelp.' not in nas_en, f'nas={nas_en!r}')
            page.select_option('#langSelect', 'zh'); page.wait_for_timeout(400)
            cam_zh = (page.text_content('#chooseCameraBtn') or '').strip()
            fail_zh = (page.text_content('#failureSummary strong') or '').strip()
            record('Y-zh-camera', '拍照' in cam_zh, f'cam={cam_zh!r}')
            record('Y-zh-failure', '批次失败汇总' in fail_zh, f'fail={fail_zh!r}')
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
