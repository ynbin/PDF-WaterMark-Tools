#!/usr/bin/env python3
import base64
from pathlib import Path
from playwright.sync_api import sync_playwright

base = Path('/tmp/v116-build')
with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path='/usr/local/bin/chromium',
        headless=True,
        args=['--no-sandbox', '--disable-dev-shm-usage'],
    )
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.goto((base / 'browser-test.html').as_uri(), wait_until='load', timeout=60000)
    page.wait_for_function('() => !!window.PDFEncrypt && !!window.PDFLib', timeout=15000)
    result = page.evaluate('async () => await window.__test()')
    (base / 'browser-enc.pdf').write_bytes(base64.b64decode(result['b64']))
    result['b64'] = '<omitted>'
    result['page_errors'] = errors
    print(result)
    browser.close()
