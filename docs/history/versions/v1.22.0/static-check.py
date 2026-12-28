# -*- coding: utf-8 -*-
"""v1.22 静态检查：内联 JS 语法、真实外部引用、关键符号、版本号。"""
import re, os, subprocess, sys, hashlib
from html.parser import HTMLParser

PATH = "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
OUTDIR = "/tmp/v122-build/blocks"
os.makedirs(OUTDIR, exist_ok=True)
s = open(PATH, encoding="utf-8").read()
fails = []

# 1) 提取无 src 的内联 <script> 块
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
print("tag counts:", {k: p.tags.get(k, 0) for k in ("script", "link", "textarea", "select", "label", "em")})
if p.ext:
    fails.append(f"external refs found: {p.ext}")
else:
    print("external http(s) refs in real tags: 0")

# 3) 关键符号
need = [
    "renderWmTextTemplate", "withRenderedWmText", "buildItemWmContext", "buildPreviewWmContext",
    "updateBeforeUnloadGuard", "removeFileById", "ERR_FIELD_MAP", "aria-invalid",
    'id="wmLayout"', "layout: el.wmLayout", "opts.layout === 'center'",
    "help.deleteFile", "run.leaveGuard", "wm.layoutTile", "wm.layoutCenter",
    "text.split(/\\r\\n|\\r|\\n/)", "toggleAllVisibleFiles(true)",
]
for sym in need:
    if sym not in s:
        fails.append(f"missing symbol: {sym}")
print("symbol check done")

# 4) 版本号
n_new = s.count("v1.22.0"); n_old = s.count("v1.21.0")
print(f"v1.22.0 occurrences: {n_new}; residual v1.21.0: {n_old}")
if n_new != 4 or n_old != 0:
    fails.append(f"version count unexpected new={n_new} old={n_old}")

# 5) textarea 结构
if '<textarea id="wmText"' not in s or 'id="wmText"' in re.sub(r'<textarea[^>]*id="wmText"[^>]*>.*?</textarea>', '', s, flags=re.S):
    pass
print("textarea wmText present:", '<textarea id="wmText"' in s)

print("\nSHA256:", hashlib.sha256(s.encode("utf-8")).hexdigest())
if fails:
    print("\n=== STATIC CHECK FAIL ===")
    for f in fails: print(f)
    sys.exit(1)
print("\n=== STATIC CHECK PASS ===")
