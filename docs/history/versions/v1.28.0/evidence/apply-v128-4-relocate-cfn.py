# -*- coding: utf-8 -*-
"""v1.28.0 阶段4：修复 updateWmTextCount 作用域。
原定义误嵌在 bindEvents() 内（onParamChange 同层），导致外层 applyWmSettings/初始化
ReferenceError。将其与常量上移到 IIFE 外层 applyWmSettings 之前；onParamChange 经作用域链仍可见。"""
import re, sys, io
PATH = "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
s = io.open(PATH, encoding="utf-8").read()

# 1) 删除误嵌在 bindEvents 内的定义块（从 var 常量到函数闭合，且其后紧跟 onParamChange）
pat = re.compile(
    r"[ \t]*var WM_TEXT_SOFT_LIMIT = 60;\s*"
    r"function updateWmTextCount\(\) \{.*?\n  \}\n\s*\n"
    r"(?=  function onParamChange\(\) \{)",
    re.S)
matches = pat.findall(s)
if len(matches) != 1:
    print("[ABORT] misplaced block matches:", len(matches)); sys.exit(1)
s = pat.sub("", s, count=1)
print("[OK] removed misplaced nested definition")

# 2) 在外层 applyWmSettings 前插入
anchor = "  function applyWmSettings(settings, presetKey) {"
if s.count(anchor) != 1:
    print("[ABORT] applyWmSettings anchor count:", s.count(anchor)); sys.exit(1)
block = (
    "  var WM_TEXT_SOFT_LIMIT = 60;\n"
    "  function updateWmTextCount() {\n"
    "    if (!el.wmText || !el.wmTextCount) return;\n"
    "    var n = el.wmText.value.length;\n"
    "    el.wmTextCount.textContent = tr('wm.textCount', { n: n, max: 120 });\n"
    "    var long = n > WM_TEXT_SOFT_LIMIT;\n"
    "    el.wmTextCount.classList.toggle('is-warn', long);\n"
    "    if (el.wmTextWarn) {\n"
    "      el.wmTextWarn.textContent = tr('wm.textLongWarn');\n"
    "      el.wmTextWarn.hidden = !long;\n"
    "    }\n"
    "  }\n\n"
)
s = s.replace(anchor, block + anchor, 1)
print("[OK] inserted outer-scope definition before applyWmSettings")

# 3) 校验：定义仅 1 处，调用 3 处，且定义行早于 applyWmSettings 调用
assert s.count("function updateWmTextCount") == 1
assert s.count("updateWmTextCount();") == 3
io.open(PATH, "w", encoding="utf-8").write(s)
print("phase4 written, bytes:", len(s.encode("utf-8")))
