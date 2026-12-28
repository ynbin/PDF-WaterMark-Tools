# -*- coding: utf-8 -*-
"""v1.21.0 断言式补丁：默认加密方式改为 random + 生成后导出强提示。
任一替换组命中数 != 预期则整体不写回。基线 before-v121.html = v1.20.0 SHA 53bded0c。"""
import hashlib, sys, pathlib

PATH = pathlib.Path("/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html")

raw = PATH.read_bytes()
content = raw.decode("utf-8")
NL = "\r\n" if "\r\n" in content else "\n"
def R(s):
    return s.replace("\n", NL)

# (编号, old, new, 预期命中数)
GROUPS = [
    # P01 HTML option 默认 selected 移动 + fallback 文案
    ("P01a-none-option",
     '              <option value="none" selected data-i18n="security.modeNone">不加密（默认，兼容旧版）</option>',
     '              <option value="none" data-i18n="security.modeNone">不加密（兼容旧版）</option>', 1),
    ("P01b-random-option",
     '              <option value="random" data-i18n="security.modeRandom">每文件随机权限密码（打开/打印免密，16-18 位）</option>',
     '              <option value="random" selected data-i18n="security.modeRandom">每文件随机权限密码（默认；打开/打印免密，16-18 位）</option>', 1),

    # P02 i18n zh/en 文案默认标记 + 新增 randomExportHint
    ("P02a-zh-modeNone",
     "      'security.modeNone': '不加密（默认，兼容旧版）',",
     "      'security.modeNone': '不加密（兼容旧版）',", 1),
    ("P02b-zh-modeRandom",
     "      'security.modeRandom': '每文件随机权限密码（打开/打印免密，16-18 位）',",
     "      'security.modeRandom': '每文件随机权限密码（默认；打开/打印免密，16-18 位）',", 1),
    ("P02c-en-modeNone",
     "      'security.modeNone': 'None (default, backward compatible)',",
     "      'security.modeNone': 'None (backward compatible)',", 1),
    ("P02d-en-modeRandom",
     "      'security.modeRandom': 'Per-file random permission password (open/print free, 16-18 chars)',",
     "      'security.modeRandom': 'Per-file random permission password (default; open/print free, 16-18 chars)',", 1),
    ("P02e-zh-randomExportHint",
     "      'security.exportList': '导出随机权限密码清单',\n",
     "      'security.exportList': '导出随机权限密码清单',\n"
     "      'security.randomExportHint': '本批 {n} 个 PDF 已使用每文件随机所有者密码。密码仅保存在本次页面内存中，关闭页面后无法找回（PDF 仍可正常打开与打印，但无法在阅读器中解除编辑限制）。请立即点上方「导出随机权限密码清单」保存 CSV，或在各结果详情中复制密码。',\n", 1),
    ("P02f-en-randomExportHint",
     "      'security.exportList': 'Export random permission password list',\n",
     "      'security.exportList': 'Export random permission password list',\n"
     "      'security.randomExportHint': '{n} PDF(s) in this batch use per-file random owner passwords. They are kept only in this page memory and cannot be recovered after closing the page (PDFs still open and print, but editing restrictions cannot be removed in a reader). Please click \"Export random permission password list\" above to save the CSV now, or copy passwords from each result detail.',\n", 1),

    # P03 结果区强提示 DOM（工具栏 </div> 后、dl-hint 前）
    ("P03-randomExportHint-dom",
     '        <span id="resultStats" class="result-stats"></span>\n'
     '      </div>\n'
     '      <p class="dl-hint"><span data-i18n="hint.part1">',
     '        <span id="resultStats" class="result-stats"></span>\n'
     '      </div>\n'
     '      <p id="randomExportHint" class="random-pw-warn" hidden></p>\n'
     '      <p class="dl-hint"><span data-i18n="hint.part1">', 1),

    # P04 el 缓存
    ("P04-el-cache",
     "    exportRandomPwBtn: document.getElementById('exportRandomPwBtn'),\n",
     "    exportRandomPwBtn: document.getElementById('exportRandomPwBtn'),\n"
     "    randomExportHint: document.getElementById('randomExportHint'),\n", 1),

    # P05 updateRandomPwLink 驱动提示条
    ("P05-updateRandomPwLink",
     "    var n = built.count;\n"
     "    el.exportRandomPwBtn.hidden = n === 0;\n",
     "    var n = built.count;\n"
     "    el.exportRandomPwBtn.hidden = n === 0;\n"
     "    if (el.randomExportHint) {\n"
     "      var showRandomHint = n > 0 && !state.running;\n"
     "      el.randomExportHint.hidden = !showRandomHint;\n"
     "      if (showRandomHint) {\n"
     "        el.randomExportHint.textContent = tr('security.randomExportHint', { n: n });\n"
     "      }\n"
     "    }\n", 1),

    # P06 版本号 4 处运行值（注释行不动）
    ("P06a-version-span",
     '<span id="appVersion" class="app-version">v1.20.0</span>',
     '<span id="appVersion" class="app-version">v1.21.0</span>', 1),
    ("P06b-version-history",
     "      version: (el.appVersion && el.appVersion.textContent.trim()) || 'v1.20.0',",
     "      version: (el.appVersion && el.appVersion.textContent.trim()) || 'v1.21.0',", 1),
    ("P06c-version-manifest",
     "        appVersion: el.appVersion ? el.appVersion.textContent.trim() : 'v1.20.0',",
     "        appVersion: el.appVersion ? el.appVersion.textContent.trim() : 'v1.21.0',", 1),
    ("P06d-version-diagnostic",
     "    var version = el.appVersion ? el.appVersion.textContent.trim() : 'v1.20.0';",
     "    var version = el.appVersion ? el.appVersion.textContent.trim() : 'v1.21.0';", 1),
]

# 先全部断言
for name, old, new, exp in GROUPS:
    old_n = R(old)
    cnt = content.count(old_n)
    if cnt != exp:
        print(f"[FAIL] {name}: expected {exp} hit(s), got {cnt}; abort, no write.")
        sys.exit(1)
    print(f"[OK]   {name}: {cnt} hit(s)")

# 全部命中后替换
for name, old, new, exp in GROUPS:
    content = content.replace(R(old), R(new), 1)

PATH.write_bytes(content.encode("utf-8"))
sha = hashlib.sha256(PATH.read_bytes()).hexdigest()
print("-" * 60)
print("WRITTEN:", PATH)
print("BYTES:", PATH.stat().st_size)
print("SHA256:", sha)
