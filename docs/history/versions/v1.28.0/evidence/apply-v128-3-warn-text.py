# -*- coding: utf-8 -*-
"""v1.28.0 阶段3：补全 wmTextWarn 文案写入，避免空提示/死键。事务式。"""
import sys, io
PATH = "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
s = io.open(PATH, encoding="utf-8").read()
old = ("    var long = n > WM_TEXT_SOFT_LIMIT;\n"
       "    el.wmTextCount.classList.toggle('is-warn', long);\n"
       "    if (el.wmTextWarn) el.wmTextWarn.hidden = !long;\n")
new = ("    var long = n > WM_TEXT_SOFT_LIMIT;\n"
       "    el.wmTextCount.classList.toggle('is-warn', long);\n"
       "    if (el.wmTextWarn) {\n"
       "      el.wmTextWarn.textContent = tr('wm.textLongWarn');\n"
       "      el.wmTextWarn.hidden = !long;\n"
       "    }\n")
if s.count(old) != 1:
    print("[ABORT] anchor count:", s.count(old)); sys.exit(1)
s = s.replace(old, new, 1)
io.open(PATH, "w", encoding="utf-8").write(s)
print("phase3 written, bytes:", len(s.encode("utf-8")))
