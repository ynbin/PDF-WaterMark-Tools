# -*- coding: utf-8 -*-
"""v1.24 静态检查：内联 JS 语法、真实外部引用、v1.23 回归符号 + v1.24 五方案符号、版本号。"""
import re, os, subprocess, sys, hashlib
from html.parser import HTMLParser

PATH = "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
OUTDIR = "/tmp/v124-build/blocks"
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

# 3) 关键符号：v1.23 回归保护 + v1.24 五方案
need = [
    # v1.23 回归保护
    "renderWmTextTemplate", "withRenderedWmText", "buildItemWmContext", "buildPreviewWmContext",
    "updateBeforeUnloadGuard", "removeFileById", "ERR_FIELD_MAP", "aria-invalid",
    'id="wmLayout"', "opts.layout === 'center'",
    "help.deleteFile", "run.leaveGuard", "wm.layoutTile", "wm.layoutCenter",
    "toggleAllVisibleFiles(true)",
    'id="resultSort"', "RESULT_SORT_STORAGE_KEY", "loadResultSortPreference",
    "state.resultSort", "sort === 'nameAsc'", "sort === 'failFirst'",
    'id="wmPlaceholderChips"', 'id="namePlaceholderChips"', "insertAtCursor",
    "result.selectAria", "row.setAttribute('role', 'listitem')", 'id="resultList" class="result-list" role="list"',
    'id="wmAnglePresets"', "syncAnglePresetActive", "data-angle",
    "dedupeDuplicateSelection", "queue.dedupeBtn", "queue.dedupeDone",
    # v1.24 P 页面范围
    "function parsePageRange", 'id="pdfPageRange"', 'id="err-pdfPageRange"',
    "pageRange: el.pdfPageRange", "err.pageRangeOutOfRange", "opts.pageRange",
    "parsePageRange(pageRange, total)",
    # v1.24 M 元数据
    'id="metaTitle"', 'id="metaAuthor"', 'id="metaSubject"', 'id="metaKeywords"', 'id="metaClearProducer"',
    "collectMetadataSettings", "doc.setProducer('')", "wb-image-pdf-metadata-v1",
    "restoreMetadataSettings",
    # v1.24 I 体检定位
    "function locateQueueFile", "queueLocateDupBtn", "queue.locateDupBtn",
    "row.notice", "queue-locate-flash", "data-file-id", "queue.locateNotFound",
    "queue.locateAria",
    # v1.24 U 全局异常兜底
    "function initGlobalErrorGuard", "function buildGlobalDiagnostic", 'id="globalErrorGuard"',
    "unhandledrejection", "globalError.guardText", "globalErrorGuardCopy",
    # v1.24 Z ZIP 排序
    'id="zipEntrySort"', "wb-image-pdf-zip-sort-v1", "manifestNames",
    "zipEntrySort: (el.zipEntrySort", "localeCompare(b, 'zh-Hans-CN'",
]
for sym in need:
    if sym not in s:
        fails.append(f"missing symbol: {sym}")
print("symbol check done:", len(need), "symbols")

# 4) 版本号：v1.24.0 运行值 + 注释；v1.23.0 仅保留 1 处 CSS 历史注释；v1.22.0 残留 0
n_new = s.count("v1.24.0"); n_old = s.count("v1.23.0"); n_prev = s.count("v1.22.0")
print(f"v1.24.0 occurrences: {n_new}; residual v1.23.0: {n_old}; residual v1.22.0: {n_prev}")
if n_new < 8:
    fails.append(f"v1.24.0 count too low: {n_new}")
if n_old != 1:
    fails.append(f"v1.23.0 residual expected 1 (CSS history comment), got {n_old}")
if n_prev != 0:
    fails.append(f"v1.22.0 residual: {n_prev}")

# 5) 结构
print("textarea wmText present:", '<textarea id="wmText"' in s)
print("details metadata present:", '<details class="metadata-details' in s)
print("zipEntrySort select present:", '<select id="zipEntrySort"' in s)

print("\nSHA256:", hashlib.sha256(s.encode("utf-8")).hexdigest())
if fails:
    print("\n=== STATIC CHECK FAIL ===")
    for f in fails: print(f)
    sys.exit(1)
print("\n=== STATIC CHECK PASS ===")
