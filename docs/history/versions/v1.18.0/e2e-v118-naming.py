#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.18.0 专项 E2E：输出文件名占位符修复（bug3）。

预览层矩阵（纯前端、不生成）覆盖：
- 默认 {original}.pdf 对已含 .pdf 源文件不再产生 .pdf.pdf；jpg/png/大写扩展名正确归一；
- {name}-watermarked.pdf、{index:03d}_{name}.pdf 补零；
- {original}{ext}.pdf 对 PDF 输入的连续重复扩展名折叠。
真实下载端到端：默认模板 sample-a.pdf -> 下载名 sample-a.pdf；photo.jpg -> photo.pdf。
"""
import re
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from PIL import Image

HTML = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
OUT = Path('/tmp/v118-build/e2e-naming')
OUT.mkdir(parents=True, exist_ok=True)

results = []


def record(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def make_pdf(path, line):
    c = canvas.Canvas(str(path), pagesize=A4)
    c.drawString(72, 760, 'v1.18 naming E2E')
    c.drawString(72, 740, line)
    c.showPage()
    c.save()


def make_image(path, color):
    Image.new('RGB', (800, 600), color).save(str(path), 'JPEG' if path.suffix.lower() == '.jpg' else 'PNG')


def new_page(browser):
    ctx = browser.new_context(accept_downloads=True)
    page = ctx.new_page()
    errors, requests = [], []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('request', lambda req: requests.append(req.url))
    page.goto(HTML.as_uri(), wait_until='load', timeout=60000)
    page.wait_for_function('() => !!window.Converter && !!window.I18n', timeout=30000)
    return ctx, page, errors, requests


def upload(page, paths):
    page.set_input_files('#fileInput', [str(p) for p in paths])
    page.wait_for_function(
        f"() => document.querySelectorAll('#fileList .file-row, #fileList li').length >= {len(paths)}",
        timeout=15000)
    page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)


def open_preview(page):
    page.click('#namePreviewToggleBtn')
    page.wait_for_selector('#namePreviewPanel:not([hidden])', timeout=10000)


def set_template(page, tpl):
    page.fill('#pdfNameTemplate', tpl)
    page.evaluate(
        "() => { const e=document.getElementById('pdfNameTemplate');"
        " e.dispatchEvent(new Event('input',{bubbles:true}));"
        " e.dispatchEvent(new Event('change',{bubbles:true})); }")
    page.wait_for_timeout(200)


def preview_outputs(page):
    return page.evaluate(
        "() => Array.from(document.querySelectorAll('#namePreviewList .name-preview-output'))"
        ".map(e => e.textContent.trim())")


def download_first(page, selector, path, timeout=240000):
    loc = page.locator(selector).first
    with page.expect_download(timeout=timeout) as info:
        loc.click()
    dl = info.value
    dl.save_as(str(path))
    return path, dl.suggested_filename


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/local/bin/chromium', headless=True,
                                args=['--no-sandbox', '--disable-dev-shm-usage'])

    sample_a = OUT / 'sample-a.pdf'
    photo_jpg = OUT / 'photo.jpg'
    pic_png = OUT / 'pic.png'
    upper_pdf = OUT / 'UPPER.PDF'
    make_pdf(sample_a, 'alpha')
    make_image(photo_jpg, (200, 80, 80))
    make_image(pic_png, (80, 160, 200))
    make_pdf(upper_pdf, 'upper')

    # ---------- 预览矩阵 ----------
    ctx, page, errors, requests = new_page(browser)
    try:
        upload(page, [sample_a, photo_jpg, pic_png, upper_pdf])
        open_preview(page)

        set_template(page, '{original}.pdf')
        outs = preview_outputs(page)
        record('default-no-double-pdf',
               all(not o.lower().endswith('.pdf.pdf') for o in outs), str(outs))
        for exp in ['sample-a.pdf', 'photo.pdf', 'pic.pdf', 'UPPER.pdf']:
            record(f'default-has-{exp}',
                   any(o == exp or o.endswith('/' + exp) for o in outs), str(outs))
        record('default-no-source-ext-leak',
               not any(('photo.jpg.pdf' in o or 'pic.png.pdf' in o or 'upper.pdf.pdf' in o.lower()) for o in outs),
               str(outs))

        set_template(page, '{name}-watermarked.pdf')
        outs = preview_outputs(page)
        record('wm-sample-a', any(o.endswith('sample-a-watermarked.pdf') for o in outs), str(outs))
        record('wm-photo', any(o.endswith('photo-watermarked.pdf') for o in outs), str(outs))

        set_template(page, '{index:03d}_{name}.pdf')
        outs = preview_outputs(page)
        prefixes = sorted({m.group(1) for o in outs
                           for m in [re.match(r'^(\d{3})_', o)] if m})
        record('index-03d-prefixes', prefixes == ['001', '002', '003', '004'], str(outs))
        bases = sorted(re.sub(r'^\d{3}_', '', o) for o in outs)
        record('index-bases', bases == ['UPPER.pdf', 'photo.pdf', 'pic.pdf', 'sample-a.pdf'], str(bases))

        set_template(page, '{original}{ext}.pdf')
        outs = preview_outputs(page)
        record('ext-collapse-pdf-inputs',
               any(o.endswith('sample-a.pdf') and not o.endswith('sample-a.pdf.pdf') for o in outs)
               and any(o.endswith('UPPER.pdf') and not o.lower().endswith('upper.pdf.pdf') for o in outs),
               str(outs))

        record('preview-no-pageerror', not errors, str(errors[:2]))
        record('preview-no-external-request',
               not [u for u in requests if u.startswith('http://') or u.startswith('https://')], '')
    except Exception as e:
        record('preview-case-exception', False, repr(e))
        try:
            print('STATUS:', page.text_content('#statusText') or '')
        except Exception:
            pass
    finally:
        ctx.close()

    # ---------- 真实下载：PDF 输入默认模板 ----------
    ctx, page, errors, requests = new_page(browser)
    try:
        upload(page, [sample_a])
        set_template(page, '{original}.pdf')
        page.click('#runBtn')
        page.wait_for_function(
            "() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 1", timeout=240000)
        path, sug = download_first(page, '#resultList a.js-dl-pdf', OUT / 'dl-sample.pdf')
        record('download-default-sample-name', sug == 'sample-a.pdf', f'suggested={sug!r}')
        record('download-sample-valid-pdf', len(PdfReader(str(path)).pages) >= 1)
        record('download-sample-no-pageerror', not errors, str(errors[:2]))
    except Exception as e:
        record('download-sample-exception', False, repr(e))
    finally:
        ctx.close()

    # ---------- 真实下载：JPG 输入归一为 .pdf ----------
    ctx, page, errors, requests = new_page(browser)
    try:
        upload(page, [photo_jpg])
        set_template(page, '{original}.pdf')
        page.click('#runBtn')
        page.wait_for_function(
            "() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 1", timeout=240000)
        path, sug = download_first(page, '#resultList a.js-dl-pdf', OUT / 'dl-photo.pdf')
        record('download-jpg-to-pdf-name', sug == 'photo.pdf', f'suggested={sug!r}')
        record('download-jpg-valid-pdf', len(PdfReader(str(path)).pages) >= 1)
        record('download-jpg-no-pageerror', not errors, str(errors[:2]))
    except Exception as e:
        record('download-jpg-exception', False, repr(e))
    finally:
        ctx.close()

    # ---------- 真实下载：大写 .PDF 扩展名归一 ----------
    ctx, page, errors, requests = new_page(browser)
    try:
        upload(page, [upper_pdf])
        set_template(page, '{original}.pdf')
        page.click('#runBtn')
        page.wait_for_function(
            "() => document.querySelectorAll('#resultList a.js-dl-pdf').length === 1", timeout=240000)
        path, sug = download_first(page, '#resultList a.js-dl-pdf', OUT / 'dl-upper.pdf')
        record('download-upper-normalized-name', sug == 'UPPER.pdf', f'suggested={sug!r}')
        record('download-upper-valid-pdf', len(PdfReader(str(path)).pages) >= 1)
    except Exception as e:
        record('download-upper-exception', False, repr(e))
    finally:
        ctx.close()

    browser.close()

print('\n==== SUMMARY ====')
failed = [r for r in results if not r['ok']]
for r in results:
    print(('PASS' if r['ok'] else 'FAIL'), r['case'], '-', r['detail'])
print(f'total={len(results)} passed={len(results) - len(failed)} failed={len(failed)}')
raise SystemExit(1 if failed else 0)
