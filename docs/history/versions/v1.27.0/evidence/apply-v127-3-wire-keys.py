# -*- coding: utf-8 -*-
"""v1.27.0 阶段3：接入 previewOk/Warn/Error/Missing 状态徽标与 cleanDoneTitle tooltip。事务性。"""
import sys, hashlib
PATH = "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
s = open(PATH, encoding="utf-8").read()
edits = []
def E(n,o,new,e=1): edits.append((n,o,new,e))

# 1) 清理按钮补 data-i18n-title
E("X-title-i18n",
'<button type="button" id="cleanDoneFilesBtn" class="btn btn-text btn-small" data-i18n="file.cleanDone" title="从队列移除已成功生成的输入文件（不删除磁盘文件、不影响结果）">清理已完成</button>',
'<button type="button" id="cleanDoneFilesBtn" class="btn btn-text btn-small" data-i18n="file.cleanDone" data-i18n-title="file.cleanDoneTitle" title="从队列移除已成功生成的输入文件（不删除磁盘文件、不影响结果）">清理已完成</button>')

# 2) 缺失段状态由 warn 改为 missing（4 处）
E("N-missing-status",
"tr('config.previewMissing'), 'warn'",
"tr('config.previewMissing'), 'missing'", 4)

# 3) 预览行渲染状态徽标
E("N-status-badge",
"""        var val = document.createElement('div');
        val.className = 'config-preview-value';
        val.textContent = r.value;
        main.appendChild(name);
        main.appendChild(val);
        li.appendChild(dot);""",
"""        var val = document.createElement('div');
        val.className = 'config-preview-value';
        val.textContent = r.value;
        var statusLabel = r.status === 'ok' ? tr('config.previewOk')
          : (r.status === 'bad' ? tr('config.previewError')
          : (r.status === 'missing' ? tr('config.previewMissing') : tr('config.previewWarn')));
        var status = document.createElement('span');
        status.className = 'config-preview-status is-' + r.status;
        status.textContent = statusLabel;
        main.appendChild(name);
        main.appendChild(val);
        main.appendChild(status);
        li.appendChild(dot);""")

# 4) 状态徽标 CSS
E("CSS-status",
"@media (max-width:640px){.config-preview-foot{flex-direction:column-reverse;}.config-preview-foot .btn{width:100%;}}",
"""@media (max-width:640px){.config-preview-foot{flex-direction:column-reverse;}.config-preview-foot .btn{width:100%;}}
.config-preview-status{display:inline-block;margin-top:4px;font-size:12px;padding:1px 8px;border-radius:999px;border:1px solid var(--rule);color:var(--ink-soft);}
.config-preview-status.is-ok{color:var(--verified);border-color:var(--verified);}
.config-preview-status.is-warn{color:var(--caution);border-color:var(--caution);}
.config-preview-status.is-bad{color:var(--seal);border-color:var(--seal);}
.config-preview-status.is-missing{color:var(--ink-soft);border-style:dashed;}
.config-preview-item.is-missing .config-preview-dot{background:var(--ink-soft);}""")

for name, old, new, exp in edits:
    cnt = s.count(old)
    if cnt != exp:
        print(f"[FAIL] {name}: expected {exp}, got {cnt}"); sys.exit(1)
    s = s.replace(old, new)
    print(f"[ok] {name}")
open(PATH,"w",encoding="utf-8").write(s)
print("written bytes:", len(s.encode("utf-8")), "sha256:", hashlib.sha256(s.encode("utf-8")).hexdigest())
