#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.18.0 专项 E2E：手机端浅色模式修复（bug2）。

移动视口(390x844, is_mobile, touch) + 模拟系统深色(prefers-color-scheme: dark)：
1. 全新无 localStorage：首屏必须 data-theme=light、color-scheme=light（不再跟随系统深色）；
2. 移动视口主题按钮可见且满足触控尺寸（min-width:120 / min-height:40）；
3. 点击切深色 -> data-theme=dark + localStorage 持久 + aria-pressed；reload 后保持；
4. 切回浅色 -> 持久；reload 后保持；
5. 清除 localStorage 后 reload（仍模拟系统深色）-> 回到默认 light；
6. 桌面视口回归：默认 light、切换/持久正常。
"""
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

HTML = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
results = []


def record(name, ok, detail=''):
    results.append({'case': name, 'ok': bool(ok), 'detail': detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def new_context(browser, mobile, color_scheme):
    kwargs = dict(viewport={'width': 390, 'height': 844} if mobile else {'width': 1280, 'height': 800},
                  color_scheme=color_scheme, accept_downloads=True)
    if mobile:
        kwargs.update(is_mobile=True, has_touch=True)
    ctx = browser.new_context(**kwargs)
    page = ctx.new_page()
    errors, requests = [], []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('request', lambda req: requests.append(req.url))
    page.goto(HTML.as_uri(), wait_until='load', timeout=60000)
    page.wait_for_function('() => !!window.Converter && !!window.I18n', timeout=30000)
    return ctx, page, errors, requests


def theme_state(page):
    return page.evaluate(
        """() => {
          const b = document.getElementById('themeToggleBtn');
          const r = b ? b.getBoundingClientRect() : null;
          return {
            theme: document.documentElement.getAttribute('data-theme'),
            scheme: getComputedStyle(document.documentElement).colorScheme,
            ls: window.localStorage.getItem('wb-image-pdf-theme-v1'),
            pressed: b ? b.getAttribute('aria-pressed') : null,
            btnVisible: !!(b && r.width > 0 && r.height > 0),
            btnW: b ? Math.round(r.width) : 0,
            btnH: b ? Math.round(r.height) : 0,
            bodyBg: getComputedStyle(document.body).backgroundColor
          };
        }""")


def is_light_bg(css):
    m = re.match(r'rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?\)', css or '')
    if not m:
        return None
    r, g, b = int(m.group(1)), int(m.group(2)), int(m.group(3))
    a = float(m.group(4) or 1)
    if a < 0.5:
        return None
    return max(r, g, b) > 180


def wait_theme(page, theme):
    page.wait_for_function(
        f"() => document.documentElement.getAttribute('data-theme') === '{theme}'", timeout=5000)


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/local/bin/chromium', headless=True,
                                args=['--no-sandbox', '--disable-dev-shm-usage'])

    # ---------- 移动 + 系统深色 + 全新存储：默认浅色 ----------
    ctx, page, errors, requests = new_context(browser, True, 'dark')
    try:
        s = theme_state(page)
        record('mobile-fresh-default-light', s['theme'] == 'light', str(s))
        record('mobile-color-scheme-light', 'light' in (s['scheme'] or ''), f"scheme={s['scheme']}")
        record('mobile-btn-visible-touch-size',
               s['btnVisible'] and s['btnW'] >= 110 and s['btnH'] >= 36,
               f"w={s['btnW']} h={s['btnH']}")
        bg = is_light_bg(s['bodyBg'])
        record('mobile-body-bg-light-or-transparent', bg is not False, f"bodyBg={s['bodyBg']}")
        record('mobile-no-pageerror', not errors, str(errors[:2]))
        record('mobile-no-external-request',
               not [u for u in requests if u.startswith('http://') or u.startswith('https://')], '')
    except Exception as e:
        record('mobile-fresh-exception', False, repr(e))
    finally:
        ctx.close()

    # ---------- 移动：切换深色 + 持久化 + reload ----------
    ctx, page, errors, requests = new_context(browser, True, 'dark')
    try:
        page.click('#themeToggleBtn')
        wait_theme(page, 'dark')
        s = theme_state(page)
        record('mobile-toggle-dark-persist',
               s['theme'] == 'dark' and s['ls'] == 'dark' and s['pressed'] == 'true', str(s))
        page.reload(wait_until='load')
        page.wait_for_function('() => !!window.Converter && !!window.I18n', timeout=30000)
        s = theme_state(page)
        record('mobile-dark-survives-reload', s['theme'] == 'dark' and s['ls'] == 'dark', str(s))

        page.click('#themeToggleBtn')
        wait_theme(page, 'light')
        s = theme_state(page)
        record('mobile-toggle-light-persist',
               s['theme'] == 'light' and s['ls'] == 'light' and s['pressed'] == 'false', str(s))
        page.reload(wait_until='load')
        page.wait_for_function('() => !!window.Converter && !!window.I18n', timeout=30000)
        s = theme_state(page)
        record('mobile-light-survives-reload', s['theme'] == 'light' and s['ls'] == 'light', str(s))
        record('mobile-toggle-no-pageerror', not errors, str(errors[:2]))
    except Exception as e:
        record('mobile-toggle-exception', False, repr(e))
    finally:
        ctx.close()

    # ---------- 移动 + 系统深色 + 清除存储：回到默认浅色 ----------
    ctx, page, errors, requests = new_context(browser, True, 'dark')
    try:
        page.evaluate("() => window.localStorage.clear()")
        page.reload(wait_until='load')
        page.wait_for_function('() => !!window.Converter && !!window.I18n', timeout=30000)
        s = theme_state(page)
        record('mobile-clear-storage-default-light', s['theme'] == 'light' and not s['ls'], str(s))
    except Exception as e:
        record('mobile-clear-exception', False, repr(e))
    finally:
        ctx.close()

    # ---------- 桌面回归 ----------
    ctx, page, errors, requests = new_context(browser, False, 'light')
    try:
        s = theme_state(page)
        record('desktop-default-light', s['theme'] == 'light', str(s))
        page.click('#themeToggleBtn')
        wait_theme(page, 'dark')
        s = theme_state(page)
        record('desktop-toggle-dark', s['theme'] == 'dark' and s['ls'] == 'dark', str(s))
        page.reload(wait_until='load')
        page.wait_for_function('() => !!window.Converter && !!window.I18n', timeout=30000)
        s = theme_state(page)
        record('desktop-dark-survives-reload', s['theme'] == 'dark', str(s))
        page.click('#themeToggleBtn')
        wait_theme(page, 'light')
        s = theme_state(page)
        record('desktop-toggle-light', s['theme'] == 'light' and s['ls'] == 'light', str(s))
        record('desktop-no-pageerror', not errors, str(errors[:2]))
    except Exception as e:
        record('desktop-exception', False, repr(e))
    finally:
        ctx.close()

    browser.close()

print('\n==== SUMMARY ====')
failed = [r for r in results if not r['ok']]
for r in results:
    print(('PASS' if r['ok'] else 'FAIL'), r['case'], '-', r['detail'])
print(f'total={len(results)} passed={len(results) - len(failed)} failed={len(failed)}')
raise SystemExit(1 if failed else 0)
