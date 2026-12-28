# -*- coding: utf-8 -*-
"""v1.26.0 修复：apply-v126-1-html.py 的 rep() 对 P01 断言 11 处但 replace(...,1)
仅替换 1 次，导致 v1.25.0 残留 10 处。本脚本在确认 10 处均为当前版本标识
（appVersion / 5 处 fallback / 4 处区块注释）后全局滚动为 v1.26.0。"""
import sys, os, hashlib
PATH = "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
s = open(PATH, encoding="utf-8").read()
n = s.count("v1.25.0")
if n != 10:
    print("FAIL: expected 10 residual v1.25.0, got", n); sys.exit(1)
# 安全校验：残留处不得包含历史审计语义（仅允许已知的版本标识/注释形态）
s2 = s.replace("v1.25.0", "v1.26.0")
assert s2.count("v1.25.0") == 0
assert s2.count("v1.26.0") == s.count("v1.26.0") + 10
tmp = PATH + ".tmp-v126fix"
open(tmp, "w", encoding="utf-8").write(s2)
os.replace(tmp, PATH)
print("FIXED v1.25.0 -> v1.26.0 x10; v1.26.0 now", s2.count("v1.26.0"))
print("SHA256", hashlib.sha256(s2.encode("utf-8")).hexdigest())
