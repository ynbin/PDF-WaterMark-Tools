# -*- coding: utf-8 -*-
"""v1.25 静态检查：内联 JS 语法、真实外部引用、v1.24 回归符号 + v1.25 五方案符号、版本号、
Y 方案 i18n 门禁（zh/en 键集合一致 + HTML data-i18n* 与 tr('...') 字面量引用均存在）。"""
import re, os, subprocess, sys, hashlib
from html.parser import HTMLParser

PATH = "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
OUTDIR = "/tmp/v125-build/blocks"
os.makedirs(OUTDIR, exist_ok=True)
s = open(PATH, encoding="utf-8").read()
fails = []

# 1) 提取无 src 的内联 <script> 块并 node --check
blocks = []
for m in re.finditer(r"<script\b([^>]*)>(.*?)</script>", s, flags=re.S | re.I):
    attrs, body = m.group(1), m.group(2)
    if re.search(r"\bsrc\s*=", attrs, flags=re.I):
        continue
    if body.strip():
        blocks.append(body)
print(f"inline script blocks: {len(blocks)}")
for i, b in enumerate(blocks):
    fp = os.path.join(OUTDIR, f"block_{i:02d}.js")
    open(fp, "w", encoding="utf-8").write(b)
    r = subprocess.run(["node", "--check", fp], capture_output=True, text=True)
    if r.returncode != 0:
        fails.append(f"block_{i:02d} node --check FAILED:\n{r.stderr[:1500]}")
    else:
        print(f"  block_{i:02d} OK ({len(b)} chars)")

# 2) HTMLParser 收集真实标签的外部引用
class P(HTMLParser):
    def __init__(self):
        super().__init__(); self.ext = []; self.tags = {}
    def handle_starttag(self, tag, attrs):
        self.tags[tag] = self.tags.get(tag, 0) + 1
        d = dict(attrs)
        for a in ("src", "href"):
            v = d.get(a)
            if v and re.match(r"https?://|//", v.strip()):
                self.ext.append((tag, a, v.strip()))
p = P(); p.feed(s)
print("tag counts:", {k: p.tags.get(k, 0) for k in ("script", "link", "textarea", "select", "label", "em", "details")})
if p.ext:
    fails.append(f"external refs found: {p.ext}")
else:
    print("external http(s) refs in real tags: 0")

# 3) 关键符号：v1.24 回归保护 + v1.25 五方案
need = [
    # v1.24 回归保护（代表性符号）
    "function parsePageRange", 'id="pdfPageRange"', "collectMetadataSettings",
    "function locateQueueFile", "function initGlobalErrorGuard", 'id="globalErrorGuard"',
    'id="zipEntrySort"', "wb-image-pdf-zip-sort-v1", "loadResultSortPreference",
    'id="resultSort"', "toggleAllVisibleFiles(true)", "dedupeDuplicateSelection",
    "renderWmTextTemplate", "ERR_FIELD_MAP", "aria-invalid",
    # v1.25 A 非安全上下文加密降级
    "function isWebCryptoSecure", "function applyInsecureContextGuard",
    'id="insecureContextHint"', "security.insecureContextHint", "security.insecureContextBlocked",
    "applyInsecureContextGuard();", "if (!isWebCryptoSecure())",
    # v1.25 Z NAS 取文件引导
    'class="nas-help-details"', "nasHelp.summary", "nasHelp.intro", "nasHelp.smb",
    "nasHelp.filestation", "nasHelp.note",
    # v1.25 C 批次失败汇总
    "function renderFailureSummary", "function buildAllFailuresDiagnostic", "function copyAllFailures",
    'id="failureSummary"', 'id="failureSummaryList"', 'id="copyAllFailuresBtn"',
    "status.failuresCopied", "failure.diagnosticTitle", "failure.total",
    # v1.25 S 移动拍照导入
    'id="chooseCameraBtn"', 'id="cameraInput"', 'capture="environment"',
    "btn.chooseCamera", "camera.aria",
]
for sym in need:
    if sym not in s:
        fails.append(f"missing symbol: {sym}")
print("symbol check done:", len(need), "symbols")

# 4) 版本号：v1.25.0 运行值；v1.24.0 残留 0；v1.23.0 仅 1 处 CSS 历史注释；v1.22.0 残留 0
n_new = s.count("v1.25.0"); n_old = s.count("v1.24.0"); n_prev = s.count("v1.23.0"); n_prev2 = s.count("v1.22.0")
print(f"v1.25.0 occurrences: {n_new}; residual v1.24.0: {n_old}; residual v1.23.0: {n_prev}; residual v1.22.0: {n_prev2}")
if n_new < 8:
    fails.append(f"v1.25.0 count too low: {n_new}")
if n_old != 0:
    fails.append(f"v1.24.0 residual expected 0, got {n_old}")
if n_prev != 1:
    fails.append(f"v1.23.0 residual expected 1 (CSS history comment), got {n_prev}")
if n_prev2 != 0:
    fails.append(f"v1.22.0 residual: {n_prev2}")

# 5) 结构
print("textarea wmText present:", '<textarea id="wmText"' in s)
print("details metadata present:", '<details class="metadata-details' in s)
print("details nas-help present:", '<details class="nas-help-details"' in s)
print("failureSummary present:", '<div id="failureSummary"' in s)
print("cameraInput present:", '<input type="file" id="cameraInput"' in s)

# 6) Y 方案：i18n 键集合一致性 + 引用完整性
def extract_balanced(text, open_idx):
    """从 open_idx 处的 '{' 做括号配对，跳过字符串，返回匹配 '}' 的索引。"""
    depth = 0; i = open_idx; n = len(text); quote = None
    while i < n:
        ch = text[i]
        if quote:
            if ch == "\\":
                i += 2; continue
            if ch == quote:
                quote = None
        else:
            if ch in ("'", '"', "`"):
                quote = ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return i
        i += 1
    return -1

def extract_lang_block(dict_text, lang):
    m = re.search(r"(?:^|\n)\s*" + lang + r"\s*:\s*\{", dict_text)
    if not m:
        return None
    brace = dict_text.index("{", m.start())
    end = extract_balanced(dict_text, brace)
    return dict_text[brace + 1:end]

def parse_keys(block):
    keys = set()
    for line in block.splitlines():
        m = re.match(r"\s*['\"]?([A-Za-z0-9_][A-Za-z0-9_.]*)['\"]?\s*:", line)
        if m:
            keys.add(m.group(1))
    return keys

dm = re.search(r"var\s+DICT\s*=\s*\{", s)
if not dm:
    fails.append("DICT object not found")
else:
    dbrace = s.index("{", dm.start())
    dend = extract_balanced(s, dbrace)
    dict_text = s[dbrace + 1:dend]
    zh_block = extract_lang_block(dict_text, "zh")
    en_block = extract_lang_block(dict_text, "en")
    if zh_block is None or en_block is None:
        fails.append("zh/en language block not found in DICT")
    else:
        zh_keys = parse_keys(zh_block); en_keys = parse_keys(en_block)
        print(f"i18n keys: zh={len(zh_keys)} en={len(en_keys)}")
        only_zh = sorted(zh_keys - en_keys); only_en = sorted(en_keys - zh_keys)
        if only_zh:
            fails.append(f"zh-only keys (missing in en): {only_zh}")
        if only_en:
            fails.append(f"en-only keys (missing in zh): {only_en}")
        # 引用：HTML data-i18n* 与 JS tr('...')/I18n.t('...') 字面量
        html_refs = set(re.findall(r'data-i18n(?:-aria|-placeholder|-title)?\s*=\s*"([A-Za-z0-9_.]+)"', s))
        tr_refs = set(re.findall(r"\btr\s*\(\s*['\"]([A-Za-z0-9_.]+)['\"]", s))
        i18n_refs = set(re.findall(r"\bI18n\.t\s*\(\s*['\"]([A-Za-z0-9_.]+)['\"]", s))
        refs = html_refs | tr_refs | i18n_refs
        # 动态拼接前缀（如 tr('preflight.' + reason)）：字面量以 '.' 结尾，不是完整键；
        # 显式白名单仅用于审计记录，运行时完整键必须在字典中存在（下方支撑校验）。
        DYNAMIC_PREFIXES = {"preflight."}
        dynamic_literals = sorted(k for k in refs if k.endswith(".") or k in DYNAMIC_PREFIXES)
        missing = sorted(k for k in refs if k not in zh_keys and k not in DYNAMIC_PREFIXES and not k.endswith("."))
        print(f"i18n references: html={len(html_refs)} tr={len(tr_refs)} I18n.t={len(i18n_refs)} total={len(refs)}; missing={len(missing)}")
        print("dynamic literal prefixes (excluded from static missing check):", dynamic_literals)
        for pref in sorted(DYNAMIC_PREFIXES):
            supported = sorted(k for k in zh_keys if k.startswith(pref))
            print(f"  dynamic prefix {pref!r} supported by {len(supported)} dict keys: {supported}")
            if not supported:
                fails.append(f"dynamic prefix {pref} has no supporting dict keys")
        if missing:
            fails.append(f"i18n references missing in DICT.zh: {missing}")
        # 动态键（变量/拼接）统计，仅提示不判失败
        dyn_tr = len(re.findall(r"\btr\s*\(\s*[A-Za-z_$]", s))
        print(f"dynamic/variable tr() calls (not statically checked): {dyn_tr}")

print("\nSHA256:", hashlib.sha256(s.encode("utf-8")).hexdigest())
if fails:
    print("\n=== STATIC CHECK FAIL ===")
    for f in fails: print(f)
    sys.exit(1)
print("\n=== STATIC CHECK PASS ===")
