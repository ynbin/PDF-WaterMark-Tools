# -*- coding: utf-8 -*-
"""v1.21 回归副本适配（仅改 /tmp 副本，不改 upgrade-versions 历史归档）：
- e2e-v116.py：upload_and_run 夹具在点击生成前显式选 none，保持其 none 管线测试意图
  （v1.21 起默认已是 random，默认语义由 v1.21 专项覆盖）。
- regression-smoke_test.py：版本断言 v1.19.0 -> v1.21.0；主流程与取消流程 run 前显式选 none，
  隔离加密变量、避免取消竞态受 random 加密耗时影响。
"""
import sys
from pathlib import Path

BASE = Path('/tmp/v121-build/reg-v119')
V116 = BASE / 'e2e-v116.py'
SMOKE = BASE / 'regression-smoke_test.py'

JOBS = [
    (V116, "v116-upload_and_run-none",
     "    page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)\n"
     "    page.click('#runBtn')\n"
     "    page.wait_for_selector('#resultList a.js-dl-pdf', timeout=timeout)\n",
     "    page.wait_for_selector('#runBtn:not([disabled])', timeout=30000)\n"
     "    page.select_option('#pdfSecurityMode', 'none')\n"
     "    page.click('#runBtn')\n"
     "    page.wait_for_selector('#resultList a.js-dl-pdf', timeout=timeout)\n", 1),
    (SMOKE, "smoke-version-v121",
     'assert page.text_content("#appVersion") == "v1.19.0"',
     'assert page.text_content("#appVersion") == "v1.21.0"', 1),
    (SMOKE, "smoke-main-run-none",
     '            page.wait_for_function("() => !document.querySelector(\'#runBtn\').disabled", timeout=30000)\n'
     '            page.click("#runBtn")\n'
     '            page.wait_for_selector("#resultList .result-fail", timeout=90000)\n',
     '            page.wait_for_function("() => !document.querySelector(\'#runBtn\').disabled", timeout=30000)\n'
     '            page.select_option("#pdfSecurityMode", "none")\n'
     '            page.click("#runBtn")\n'
     '            page.wait_for_selector("#resultList .result-fail", timeout=90000)\n', 1),
    (SMOKE, "smoke-cancel-run-none",
     '            cpage.wait_for_function("() => !document.querySelector(\'#runBtn\').disabled", timeout=30000)\n'
     '            cpage.click("#runBtn")\n'
     '            cpage.wait_for_selector("#cancelRunBtn:not([hidden])", timeout=10000)\n',
     '            cpage.wait_for_function("() => !document.querySelector(\'#runBtn\').disabled", timeout=30000)\n'
     '            cpage.select_option("#pdfSecurityMode", "none")\n'
     '            cpage.click("#runBtn")\n'
     '            cpage.wait_for_selector("#cancelRunBtn:not([hidden])", timeout=10000)\n', 1),
]

for path, name, old, new, exp in JOBS:
    text = path.read_text(encoding='utf-8')
    cnt = text.count(old)
    if cnt != exp:
        print(f"[FAIL] {name}: expected {exp}, got {cnt}; abort.")
        sys.exit(1)
    path.write_text(text.replace(old, new, 1), encoding='utf-8')
    print(f"[OK] {name}: {cnt} hit(s) -> {path.name}")

print("ADAPT_DONE")
