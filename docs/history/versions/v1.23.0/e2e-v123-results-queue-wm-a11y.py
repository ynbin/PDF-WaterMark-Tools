#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.23.0 专项 E2E：A 结果排序+统计 / C 结果无障碍 / E 占位符助手 / G 角度预设 / F 体检去重。

覆盖：
V  版本号 v1.23.0；无 pageerror、无外部 http(s) 请求。
G  角度快捷条：点 -45° -> #wmAngle=-45 且按钮 is-active/aria-pressed；点 90° 同步。
E  水印/命名占位符 chips 在光标处插入并触发 input；插入后可恢复。
C  结果行复选框 aria-label 含输出名；#resultList role=list、.result-row role=listitem；#resultSummary aria-live。
A  生成 3 个结果：默认 order；nameAsc/nameDesc 顺序正确；size/duration/failFirst 切换不报错；reload 持久化。
F  上传字节相同的 dup-a/dup-b + other；体检出现 #queueDedupeBtn；点击后仅调整勾选（dup-a/other 勾选、dup-b 取消），文件行数不变（不删除）。

安全：显式 none 加密，不产生/打印随机密码；下载产物仅落 /tmp 不归档。
"""
import sys, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

HTML = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
OUT = Path('/tmp/v123-build/e2e-v123')
OUT.mkdir(parents=True, exist_ok=True)
results = []


def record(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def safe(name, fn):
    try:
        fn()
    except Exception as e:
        record(name, False, f"EXC {type(e).__name__}: {str(e)[:200]}")


def make_pdf(path, tag):
    c = canvas.Canvas(str(path), pagesize=A4)
    c.drawString(72, 760, f'v1.23 {tag} sample')
    c.drawString(72, 740, 'results sort / a11y / placeholders / angle / dedupe')
    c.showPage(); c.save()


def row_names(page):
    return page.eval_on_selector_all(
        '#resultList .result-row .result-name',
        'els => els.map(e => (e.textContent || "").trim())')


def file_checks(page):
    return page.evaluate("""() => {
      const out = {};
      document.querySelectorAll('#fileList .file-item').forEach(li => {
        const nm = li.querySelector('.file-name');
        const ck = li.querySelector('.file-select');
        if (nm && ck) out[nm.textContent.trim()] = !!ck.checked;
      });
      return out;
    }""")


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/local/bin/chromium', headless=True,
                                args=['--no-sandbox', '--disable-dev-shm-usage'])
    ctx = browser.new_context(accept_downloads=True)
    page = ctx.new_page()
    errors, requests = [], []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('request', lambda req: requests.append(req.url))

    zebra = OUT / 'zebra.pdf'; alpha = OUT / 'alpha.pdf'; mango = OUT / 'mango.pdf'
    dup_src = OUT / 'dup-src.pdf'; dup_a = OUT / 'dup-a.pdf'; dup_b = OUT / 'dup-b.pdf'; other = OUT / 'other.pdf'
    make_pdf(zebra, 'zebra'); make_pdf(alpha, 'alpha'); make_pdf(mango, 'mango')
    make_pdf(dup_src, 'dupcontent'); shutil.copyfile(dup_src, dup_a); shutil.copyfile(dup_src, dup_b)
    make_pdf(other, 'other-content')

    try:
        page.goto(HTML.as_uri(), wait_until='load', timeout=60000)
        page.wait_for_function("() => !!window.Converter && !!window.PDFEncrypt && !!window.I18n && !!window.Watermark", timeout=30000)

        # ---- V 版本 ----
        ver = (page.text_content('#appVersion') or '').strip()
        record('V-version-v123', ver == 'v1.23.0', f'version={ver}')

        # ---- G 角度快捷预设 ----
        def g_angle():
            page.click('#wmAnglePresets button[data-angle="-45"]')
            page.wait_for_timeout(200)
            v = page.input_value('#wmAngle')
            active = page.get_attribute('#wmAnglePresets button[data-angle="-45"]', 'class') or ''
            pressed = page.get_attribute('#wmAnglePresets button[data-angle="-45"]', 'aria-pressed')
            record('G-angle-minus45', v == '-45' and 'is-active' in active and pressed == 'true',
                   f'value={v} class={active.strip()} pressed={pressed}')
            page.click('#wmAnglePresets button[data-angle="90"]')
            page.wait_for_timeout(200)
            v2 = page.input_value('#wmAngle')
            active90 = 'is-active' in (page.get_attribute('#wmAnglePresets button[data-angle="90"]', 'class') or '')
            active45 = 'is-active' in (page.get_attribute('#wmAnglePresets button[data-angle="-45"]', 'class') or '')
            record('G-angle-90', v2 == '90' and active90 and not active45, f'value={v2} active90={active90} active-45={active45}')
            page.click('#wmAnglePresets button[data-angle="45"]')
            page.wait_for_timeout(150)
        safe('G-angle-presets', g_angle)

        # ---- E 占位符助手 ----
        def e_placeholders():
            page.fill('#wmText', 'ABC')
            page.evaluate("() => { const t=document.getElementById('wmText'); t.focus(); t.setSelectionRange(3,3); }")
            page.click('#wmPlaceholderChips button[data-insert="{date}"]')
            page.wait_for_timeout(150)
            wv = page.input_value('#wmText')
            record('E-wm-chip-insert', wv == 'ABC{date}', f'wmText={wv!r}')

            page.fill('#pdfNameTemplate', '{original}.pdf')
            page.evaluate("() => { const t=document.getElementById('pdfNameTemplate'); t.focus(); t.setSelectionRange(t.value.length,t.value.length); }")
            page.click('#namePlaceholderChips button[data-insert="{index}"]')
            page.wait_for_timeout(150)
            nv = page.input_value('#pdfNameTemplate')
            record('E-name-chip-insert', nv.endswith('{index}') and '{original}.pdf' in nv, f'nameTpl={nv!r}')

            # 恢复默认，避免影响后续生成命名
            page.fill('#wmText', '仅供内部使用')
            page.fill('#pdfNameTemplate', '{original}.pdf')
            page.wait_for_timeout(250)
        safe('E-placeholder-chips', e_placeholders)

        # ---- A + C 生成 3 个结果 ----
        def ac_generate():
            page.set_input_files('#fileInput', [str(zebra), str(alpha), str(mango)])
            page.wait_for_selector('#fileList .file-item', timeout=15000)
            page.select_option('#pdfSecurityMode', 'none')
            page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)
            page.click('#runBtn')
            page.wait_for_function("() => document.querySelectorAll('#resultList .result-row').length >= 3", timeout=120000)
            page.wait_for_selector('#runBtn:not([disabled])', timeout=120000)
            page.wait_for_timeout(500)

            # C 无障碍
            aria = page.eval_on_selector('#resultList .result-row .result-select', 'el => el.getAttribute("aria-label") || ""')
            record('C-check-aria-label', bool(aria) and '.pdf' in aria, f'aria={aria!r}')
            rl_role = page.get_attribute('#resultList', 'role')
            row_role = page.get_attribute('#resultList .result-row', 'role')
            live = page.get_attribute('#resultSummary', 'aria-live')
            record('C-list-roles', rl_role == 'list' and row_role == 'listitem', f'list={rl_role} row={row_role}')
            record('C-summary-live', live == 'polite', f'aria-live={live}')

            # A 默认顺序
            default_sort = page.input_value('#resultSort')
            names0 = row_names(page)
            record('A-default-order', default_sort == 'order' and len(names0) == 3, f'sort={default_sort} names={names0}')

            # A nameAsc
            page.select_option('#resultSort', 'nameAsc')
            page.wait_for_timeout(300)
            names_asc = row_names(page)
            record('A-name-asc', names_asc == ['alpha.pdf', 'mango.pdf', 'zebra.pdf'], f'names={names_asc}')

            # A nameDesc
            page.select_option('#resultSort', 'nameDesc')
            page.wait_for_timeout(300)
            names_desc = row_names(page)
            record('A-name-desc', names_desc == ['zebra.pdf', 'mango.pdf', 'alpha.pdf'], f'names={names_desc}')

            # A 其余排序选项切换冒烟（不严格断言顺序，仅保证不报错且结果仍在）
            for opt in ('sizeDesc', 'durationDesc', 'failFirst'):
                page.select_option('#resultSort', opt)
                page.wait_for_timeout(250)
                n = page.eval_on_selector_all('#resultList .result-row', 'els => els.length')
                record(f'A-switch-{opt}', n == 3, f'rows={n}')

            # A 持久化：切回 nameDesc 后 reload
            page.select_option('#resultSort', 'nameDesc')
            page.wait_for_timeout(250)
            page.reload(wait_until='load', timeout=60000)
            page.wait_for_function("() => !!window.Converter && !!window.I18n", timeout=30000)
            # reload 后结果工具栏随结果区隐藏，#resultSort 为 hidden 但已 attached；用函数等待而非 visible
            page.wait_for_function("() => { const e = document.getElementById('resultSort'); return e && e.options.length === 6; }", timeout=10000)
            persisted = page.input_value('#resultSort')
            record('A-sort-persist-reload', persisted == 'nameDesc', f'after reload sort={persisted}')
        safe('A-C-generate-sort-a11y', ac_generate)

        # ---- F 体检去重（reload 后文件队列为空，直接上传） ----
        def f_dedupe():
            page.set_input_files('#fileInput', [str(dup_a), str(dup_b), str(other)])
            page.wait_for_selector('#fileList .file-item', timeout=15000)
            n_files = page.eval_on_selector_all('#fileList .file-item', 'els => els.length')
            record('F-three-files-loaded', n_files == 3, f'rows={n_files}')
            page.select_option('#pdfSecurityMode', 'none')
            page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)

            # 显式清空所有勾选，确保走“全空态”分支
            page.eval_on_selector_all('#fileList .file-select', "els => els.forEach(c => { if (c.checked) c.click(); })")
            page.wait_for_timeout(200)
            before = file_checks(page)
            record('F-initial-all-unchecked', all(v is False for v in before.values()), f'before={before}')

            page.click('#queueInspectBtn')
            page.wait_for_selector('#queueDedupeBtn', timeout=25000)
            dup_items = page.eval_on_selector_all('#queueHealthList .queue-health-item.is-duplicate', 'els => els.length')
            record('F-duplicate-group-shown', dup_items >= 1, f'dupItems={dup_items}')

            page.click('#queueDedupeBtn')
            page.wait_for_timeout(500)

            n_after = page.eval_on_selector_all('#fileList .file-item', 'els => els.length')
            record('F-files-not-deleted', n_after == 3, f'rows after dedupe={n_after}')

            after = file_checks(page)
            record('F-dedupe-checkboxes',
                   after.get('dup-a.pdf') is True and after.get('dup-b.pdf') is False and after.get('other.pdf') is True,
                   f'after={after}')
            # 重复按钮在重建后仍可用（重复组仍在）
            btn_still = page.query_selector('#queueDedupeBtn') is not None
            record('F-dedupe-button-rebuilt', btn_still, 'button present after renderQueueHealth')
        safe('F-queue-dedupe', f_dedupe)

        # ---- 汇总：pageerror / 外部请求 ----
        ext = [u for u in requests if u.startswith('http://') or u.startswith('https://')]
        record('Z-no-pageerror', len(errors) == 0, f'errors={errors[:3]}')
        record('Z-no-external-request', len(ext) == 0, f'ext={ext[:3]}')

    finally:
        browser.close()

print("\n==== SUMMARY ====")
passed = sum(1 for r in results if r['ok'])
for r in results:
    print(f"[{'PASS' if r['ok'] else 'FAIL'}] {r['case']} {r['detail']}")
print(f"\n{passed}/{len(results)} passed")
sys.exit(0 if passed == len(results) else 1)
