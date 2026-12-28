#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.18.0 静态检查：提取全部内联 <script> 块逐块 node --check；
统计外部 http(s) script/link 引用；输出 SHA-256 与字节数。"""
import hashlib
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

SRC = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
OUTDIR = Path('/tmp/v118-build/check-final')
OUTDIR.mkdir(parents=True, exist_ok=True)


class ScriptExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks = []
        self._cur = None
        self._in = False
        self.external_scripts = 0

    def handle_starttag(self, tag, attrs):
        if tag.lower() == 'script':
            d = dict(attrs)
            if d.get('src'):
                self.external_scripts += 1
                self._cur = None
                self._in = False
            else:
                self._cur = []
                self._in = True

    def handle_endtag(self, tag):
        if tag.lower() == 'script' and self._in:
            self.blocks.append(''.join(self._cur or []))
            self._cur = None
            self._in = False

    def handle_data(self, data):
        if self._in and self._cur is not None:
            self._cur.append(data)


html = SRC.read_text(encoding='utf-8')
parser = ScriptExtractor()
parser.feed(html)

fail = 0
for i, block in enumerate(parser.blocks):
    p = OUTDIR / f'block_{i:02d}.js'
    p.write_text(block, encoding='utf-8')
    r = subprocess.run(['node', '--check', str(p)], capture_output=True, text=True)
    if r.returncode != 0:
        fail += 1
        print(f'FAIL block {i:02d} ({len(block)} chars):\n{r.stderr[:800]}')
    else:
        print(f'OK block {i:02d} ({len(block)} chars)')

ext_links = re.findall(r'<link\b[^>]*\bhref=["\']https?://', html, flags=re.I)
ext_scripts = re.findall(r'<script\b[^>]*\bsrc=["\']https?://', html, flags=re.I)
print(f'inline script blocks: {len(parser.blocks)}')
print(f'external http script tags: {len(ext_scripts)}; external http link tags: {len(ext_links)}')
print(f'sha256: {hashlib.sha256(html.encode("utf-8")).hexdigest()}')
print(f'bytes: {len(html.encode("utf-8"))}')
sys.exit(1 if fail or ext_scripts or ext_links else 0)
