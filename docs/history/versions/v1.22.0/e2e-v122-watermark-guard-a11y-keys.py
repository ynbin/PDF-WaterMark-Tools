#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.22.0 专项 E2E：G 水印布局 / K 占位符多行 / O 离开保护 / R 表单 ARIA / S 队列键盘。

覆盖：
G1 首次加载 #wmLayout=tile；切 center 后生成调用 opts.layout=center；reload 后持久化 center；切回 tile。
K1 textarea 多行 + {date}/{original}/{name} 占位符按文件渲染，未知 {xxx} 原样保留。
O1 生成进行中 window.onbeforeunload 挂载；全部失败收尾后卸载。
R1 清空水印文字 -> #wmText[aria-invalid=true][aria-describedby=err-text]；恢复后移除；命名模板联动。
S1 聚焦文件行 Delete 移除；聚焦文件列表 Ctrl/⌘+A 全选可见文件。
V  版本号 v1.22.0；无 pageerror、无外部 http(s) 请求。

安全：显式选择 none 加密模式，不产生/打印随机 owner 密码；下载产物仅落 /tmp 不归档。
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

HTML = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
OUT = Path('/tmp/v122-build/e2e-v122')
OUT.mkdir(parents=True, exist_ok=True)
results = []


def record(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def make_pdf(path, tag):
    c = canvas.Canvas(str(path), pagesize=A4)
    c.drawString(72, 760, f'v1.22 {tag} sample')
    c.drawString(72, 740, 'watermark layout / placeholder / guard / a11y / keys')
    c.showPage(); c.save()


def inject_hook(page):
    page.evaluate("""() => {
      if (window.__wmHooked) return;
      window.__wmCalls = [];
      const orig = window.Watermark.apply;
      window.Watermark.apply = function (c, o) {
        window.__wmCalls.push({ layout: o && o.layout, text: o && o.text });
        return orig.apply(this, arguments);
      };
      window.__wmHooked = true;
    }""")


def last_wm_call(page):
    return page.evaluate("() => { const a = window.__wmCalls || []; return a.length ? a[a.length-1] : null; }")


def gen_and_download(page, out_name, timeout=120000):
    page.evaluate("() => { window.__wmCalls = []; }")
    page.click('#runBtn')
    page.wait_for_selector('#resultList a.js-dl-pdf', timeout=timeout)
    loc = page.locator('#resultList a.js-dl-pdf').last
    with page.expect_download(timeout=timeout) as info:
        loc.click()
    dl = info.value
    p = OUT / out_name
    dl.save_as(str(p))
    return p


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/local/bin/chromium', headless=True,
                                args=['--no-sandbox', '--disable-dev-shm-usage'])
    ctx = browser.new_context(accept_downloads=True)
    page = ctx.new_page()
    errors, requests = [], []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('request', lambda req: requests.append(req.url))

    s1 = OUT / 'sample.pdf'; s2 = OUT / 'sample2.pdf'
    make_pdf(s1, 'one'); make_pdf(s2, 'two')

    try:
        page.goto(HTML.as_uri(), wait_until='load', timeout=60000)
        page.wait_for_function("() => !!window.Converter && !!window.PDFEncrypt && !!window.I18n && !!window.Watermark", timeout=30000)

        # ---- V 版本 ----
        ver = (page.text_content('#appVersion') or '').strip()
        record('V-version-v122', ver == 'v1.22.0', f'version={ver}')

        # ---- G1 默认 tile ----
        inject_hook(page)
        layout0 = page.input_value('#wmLayout')
        record('G1-default-tile', layout0 == 'tile', f'layout={layout0}')

        # ---- G1 切 center 并生成 ----
        page.set_input_files('#fileInput', [str(s1)])
        page.wait_for_selector('#fileList .file-item', timeout=15000)
        page.select_option('#pdfSecurityMode', 'none')
        page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)
        page.select_option('#wmLayout', 'center')
        page.wait_for_timeout(400)
        p1 = gen_and_download(page, 'g-center.pdf')
        call = last_wm_call(page)
        record('G1-center-apply-layout', bool(call) and call.get('layout') == 'center',
               f"last={call and call.get('layout')}")
        record('G1-download-nonempty', p1.exists() and p1.stat().st_size > 1000, f'{p1.stat().st_size if p1.exists() else 0}B')

        # ---- G1 reload 持久化 center，再切回 tile ----
        page.reload(wait_until='load', timeout=60000)
        page.wait_for_function("() => !!window.Converter && !!window.I18n", timeout=30000)
        page.wait_for_selector('#wmLayout', timeout=10000)
        layout_reload = page.input_value('#wmLayout')
        record('G1-persist-center-after-reload', layout_reload == 'center', f'layout={layout_reload}')
        page.select_option('#wmLayout', 'tile')
        page.wait_for_timeout(300)

        # ---- K1 占位符 + 多行 ----
        inject_hook(page)
        page.set_input_files('#fileInput', [str(s1)])
        page.wait_for_selector('#fileList .file-item', timeout=15000)
        page.select_option('#pdfSecurityMode', 'none')
        page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)
        ktext = '{date}-{original}\n{name}-{unknownX}'
        page.fill('#wmText', ktext)
        page.wait_for_timeout(300)
        p2 = gen_and_download(page, 'k-placeholder.pdf')
        kcall = last_wm_call(page)
        kt = (kcall or {}).get('text', '')
        import re as _re
        has_date = bool(_re.search(r'\d{4}-\d{2}-\d{2}', kt))
        record('K1-date-replaced', has_date, kt.replace('\n', ' | ')[:120])
        record('K1-original-replaced', 'sample' in kt and '{original}' not in kt, kt.replace('\n', ' | ')[:120])
        record('K1-name-replaced', 'sample.pdf' in kt and '{name}' not in kt, kt.replace('\n', ' | ')[:120])
        record('K1-multiline-kept', '\n' in kt, 'contains newline')
        record('K1-unknown-placeholder-kept', '{unknownX}' in kt, kt.replace('\n', ' | ')[:120])
        record('K1-download-nonempty', p2.exists() and p2.stat().st_size > 1000, f'{p2.stat().st_size if p2.exists() else 0}B')

        # ---- R1 ARIA 联动 ----
        page.fill('#wmText', '')
        page.wait_for_function("() => document.getElementById('wmText').getAttribute('aria-invalid') === 'true'", timeout=10000)
        desc = page.get_attribute('#wmText', 'aria-describedby')
        record('R1-wmText-aria-invalid', True, f'describedby={desc}')
        record('R1-wmText-aria-describedby', desc == 'err-text', f'desc={desc}')
        page.fill('#wmText', '仅供内部使用')
        page.wait_for_function("() => !document.getElementById('wmText').hasAttribute('aria-invalid')", timeout=10000)
        record('R1-wmText-aria-cleared', True)

        # 命名模板联动（同名映射）
        name_default = page.input_value('#pdfNameTemplate')
        page.fill('#pdfNameTemplate', '')
        page.wait_for_function("() => document.getElementById('pdfNameTemplate').getAttribute('aria-invalid') === 'true'", timeout=10000)
        ndesc = page.get_attribute('#pdfNameTemplate', 'aria-describedby')
        record('R1-nameTemplate-aria-invalid', ndesc == 'err-pdfNameTemplate', f'desc={ndesc}')
        page.fill('#pdfNameTemplate', name_default or '{original}.pdf')
        page.wait_for_function("() => !document.getElementById('pdfNameTemplate').hasAttribute('aria-invalid')", timeout=10000)
        record('R1-nameTemplate-aria-cleared', True)

        # ---- S1 队列键盘：先清空再上传 2 个文件 ----
        page.click('#clearBtn')
        page.wait_for_function("() => document.querySelectorAll('#fileList .file-item').length === 0", timeout=10000)
        page.set_input_files('#fileInput', [str(s1), str(s2)])
        page.wait_for_selector('#fileList .file-item', timeout=15000)
        n_rows = page.eval_on_selector_all('#fileList .file-item', 'els => els.length')
        record('S1-two-files-loaded', n_rows == 2, f'rows={n_rows}')

        first_id = page.eval_on_selector('#fileList .file-item', 'el => el.getAttribute("data-id")')
        page.focus(f'#fileList .file-item[data-id="{first_id}"]')
        page.keyboard.press('Delete')
        page.wait_for_timeout(300)
        n_after_del = page.eval_on_selector_all('#fileList .file-item', 'els => els.length')
        record('S1-delete-removes-focused', n_after_del == 1, f'rows={n_after_del}')

        remain_id = page.eval_on_selector('#fileList .file-item', 'el => el.getAttribute("data-id")')
        page.focus(f'#fileList .file-item[data-id="{remain_id}"]')
        page.keyboard.press('Control+a')
        page.wait_for_timeout(300)
        checks = page.eval_on_selector_all('#fileList .file-select', 'els => els.map(e => e.checked)')
        record('S1-ctrlA-selects-all-visible', len(checks) == 1 and checks[0] is True, f'checks={checks}')

        # ---- O1 离开保护（最后，patch 挂起 fileToCanvases） ----
        page.evaluate("""() => {
          window.__pending = [];
          window.Converter.fileToCanvases = function () {
            return new Promise(function (res) { window.__pending.push(res); });
          };
        }""")
        page.wait_for_selector('#runBtn:not([disabled])', timeout=10000)
        page.click('#runBtn')
        page.wait_for_function("() => window.onbeforeunload !== null", timeout=15000)
        guard_on = page.evaluate("() => window.onbeforeunload !== null")
        record('O1-beforeunload-mounted-running', guard_on is True)
        # 释放所有挂起（空画布 -> 业务失败收尾），等待 guard 卸载
        page.evaluate("() => { (window.__pending || []).forEach(r => r([])); window.__pending = []; }")
        page.wait_for_function("() => window.onbeforeunload === null", timeout=30000)
        guard_off = page.evaluate("() => window.onbeforeunload === null")
        record('O1-beforeunload-unmounted-after-finish', guard_off is True)
        page.evaluate("() => { /* 恢复由页面重载保证；此处不依赖原函数 */ }")

        # ---- 无外链 / 无 pageerror ----
        ext = [u for u in requests if u.startswith('http://') or u.startswith('https://')]
        record('V-no-external-request', not ext, f'ext={ext[:3]}')
        record('V-no-pageerror', not errors, str(errors[:2]))

    except Exception as e:
        record('EXCEPTION', False, repr(e))
    finally:
        ctx.close(); browser.close()

passed = sum(1 for r in results if r['ok'])
total = len(results)
print('=' * 60)
print(f'V122_SUMMARY {passed}/{total}')
raise SystemExit(0 if passed == total else 1)
