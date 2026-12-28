# -*- coding: utf-8 -*-
"""v1.28 静态检查：内联 JS 语法、真实外部引用、历史回归符号 + v1.27 五方案符号、版本号、
i18n 门禁（zh/en 键集合一致 + HTML data-i18n* 与 tr('...') 字面量引用均存在）。"""
import re, os, subprocess, sys, hashlib, tempfile
from html.parser import HTMLParser

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(_REPO, "pdf-watermark-tool.html")
OUTDIR = os.path.join(tempfile.gettempdir(), "pdfwm-static-check-blocks")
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

# 3) 关键符号：v1.25 回归保护 + v1.26 五方案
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
    # v1.26 C 手动重试接入自动重试
    "function processFileItemWithAutoRetry",
    "await processFileItemWithAutoRetry(item, k, batchStamp, opts, usedOut, desiredName, conflictStrategy);",
    # v1.26 E 浏览器环境自检
    "function collectEnvChecks", "function renderEnvCheck", "function openEnvCheck", "function closeEnvCheck",
    'id="envCheckBtn"', 'id="envCheckModal"', 'id="envCheckList"', 'id="envCheckClose"',
    "env.label.secureContext", "env.advice.insecureContext", "env.advice.network",
    # v1.26 B 运行历史导出/导入
    "function exportRunHistory", "function importHistoryFile", "function normalizeHistoryRecord",
    'id="exportHistoryBtn"', 'id="importHistoryBtn"', 'id="historyInput"',
    "history.imported", "history.importError", "history.exported",
    # v1.26 S 屏幕常亮
    "function acquireScreenWakeLock", "function releaseScreenWakeLock", "function syncScreenWakeLock",
    "navigator.wakeLock.request('screen')", "syncScreenWakeLock();",
    # v1.26 W 结果详情前后导航
    "function getDetailNavItems", "function updateDetailNav", "function navigateDetail",
    'id="detailPrevBtn"', 'id="detailNextBtn"', 'id="detailNavLabel"',
    "detail.navLabel", "navigateDetail(e.key === 'ArrowLeft' ? -1 : 1)",
    # v1.27 P 运行历史单条删除 + CSV 导出
    "function deleteHistoryRecord", "function exportRunHistoryCsv",
    'id="exportHistoryCsvBtn"', "history-delete-btn",
    "history.exportCsv", "history.deleteConfirm", "history.csvEmpty", "history.deleted",
    # v1.27 Q 结果详情一键复制 SHA/输出名
    "function copyDetailField", 'id="detailCopyShaBtn"', 'id="detailCopyNameBtn"',
    'id="detailOutputNameText"', "detail.copiedSha", "detail.copiedName", "detail.copyEmpty",
    # v1.27 N 配置导入预览确认闸门
    "function buildConfigPreview", "function openConfigPreview", "function closeConfigPreview",
    "function confirmConfigImport", 'id="configPreviewModal"', 'id="configPreviewBody"',
    'id="configPreviewConfirm"', 'id="configPreviewCancel"', 'id="configPreviewClose"',
    "config.previewTitle", "config.previewIntro", "config.previewSectionPresets",
    "config.previewOk", "config.previewWarn", "config.previewError", "config.previewMissing",
    # v1.27 X 队列批量清理已成功源文件
    "function cleanSucceededQueueFiles", "function getSucceededSourceNameSet",
    'id="cleanDoneFilesBtn"', "file.cleanDoneConfirm", "file.cleanDoneNone", "file.cleanDoneDone",
    # v1.27 J 水印预览当前页导出 PNG
    "function exportPreviewPng", 'id="previewExportPngBtn"',
    "preview.exportPng", "preview.exported", "preview.exportFail", "preview.exportEmpty",
    # v1.28 C 水印字数预警
    "function updateWmTextCount", "WM_TEXT_SOFT_LIMIT", 'id="wmTextCount"', 'id="wmTextWarn"',
    "wm.textCount", "wm.textLongWarn",
    # v1.28 B 详情弹窗下载
    'id="detailDownloadBtn"', "detail.download",
    # v1.28 A 生成完成自动滚动焦点
    "function scrollResultsIntoView", "function prefersReducedMotion", 'id="results"',
    "results.sectionAria",
    # v1.28 D 动效降级
    "@media (prefers-reduced-motion: reduce)",
    # v1.28 E 历史筛选搜索
    "function getFilteredHistory", "function historyStatusOf", 'id="historyFilter"', 'id="historySearch"',
    "history.filterAll", "history.filterSuccess", "history.filterFailed", "history.filterCancelled",
    "history.searchPlaceholder", "history.filterEmpty",
]
for sym in need:
    if sym not in s:
        fails.append(f"missing symbol: {sym}")
print("symbol check done:", len(need), "symbols")

# 4) 版本号：v1.28.0 运行值；v1.27.0 及更早残留 0；v1.23.0 仅 1 处 CSS 历史注释
n_new = s.count("v1.28.0"); n_old = s.count("v1.27.0"); n_old2 = s.count("v1.26.0")
n_prev = s.count("v1.23.0"); n_prev2 = s.count("v1.22.0")
print(f"v1.28.0 occurrences: {n_new}; residual v1.27.0: {n_old}; residual v1.26.0: {n_old2}; residual v1.23.0: {n_prev}; residual v1.22.0: {n_prev2}")
if n_new < 8:
    fails.append(f"v1.28.0 count too low: {n_new}")
if n_old != 0:
    fails.append(f"v1.27.0 residual expected 0, got {n_old}")
if n_old2 != 0:
    fails.append(f"v1.26.0 residual expected 0, got {n_old2}")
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
print("v1.26 envCheckModal present:", '<div id="envCheckModal"' in s)
print("v1.26 historyInput present:", '<input type="file" id="historyInput"' in s)
print("v1.26 detailPrevBtn present:", 'id="detailPrevBtn"' in s)
print("v1.26 envCheckList present:", '<ul id="envCheckList"' in s)
print("v1.27 exportHistoryCsvBtn present:", 'id="exportHistoryCsvBtn"' in s)
print("v1.27 configPreviewModal present:", '<div id="configPreviewModal"' in s)
print("v1.27 detailCopyShaBtn present:", 'id="detailCopyShaBtn"' in s)
print("v1.27 cleanDoneFilesBtn present:", 'id="cleanDoneFilesBtn"' in s)
print("v1.27 previewExportPngBtn present:", 'id="previewExportPngBtn"' in s)
print("v1.28 wmTextCount present:", 'id="wmTextCount"' in s)
print("v1.28 detailDownloadBtn present:", 'id="detailDownloadBtn"' in s)
print("v1.28 historyFilter present:", 'id="historyFilter"' in s)
print("v1.28 historySearch present:", 'id="historySearch"' in s)
print("v1.28 reduced-motion present:", "@media (prefers-reduced-motion: reduce)" in s)
print("v1.28 results tabindex present:", 'id="results" class="results" hidden tabindex="-1"' in s)

# 6) Y 方案：i18n 键集合一致性 + 引用完整性
def extract_balanced(text, open_idx):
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
        html_refs = set(re.findall(r'data-i18n(?:-aria|-placeholder|-title)?\s*=\s*"([A-Za-z0-9_.]+)"', s))
        tr_refs = set(re.findall(r"\btr\s*\(\s*['\"]([A-Za-z0-9_.]+)['\"]", s))
        i18n_refs = set(re.findall(r"\bI18n\.t\s*\(\s*['\"]([A-Za-z0-9_.]+)['\"]", s))
        refs = html_refs | tr_refs | i18n_refs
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
        dyn_tr = len(re.findall(r"\btr\s*\(\s*[A-Za-z_$]", s))
        print(f"dynamic/variable tr() calls (not statically checked): {dyn_tr}")

print("\nSHA256:", hashlib.sha256(s.encode("utf-8")).hexdigest())
if fails:
    print("\n=== STATIC CHECK FAIL ===")
    for f in fails: print(f)
    sys.exit(1)
print("\n=== STATIC CHECK PASS ===")
