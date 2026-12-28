# -*- coding: utf-8 -*-
"""v1.27.0 阶段1：版本号 + HTML DOM + CSS + zh/en i18n。
事务性：所有锚点计数断言通过后才一次性写回。"""
import sys, hashlib

PATH = "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
s = open(PATH, encoding="utf-8").read()
orig = s
edits = []  # (name, old, new, expected)

# 0) 版本号全局替换 v1.26.0 -> v1.27.0（期望 13 处）
edits.append(("version-bump", "v1.26.0", "v1.27.0", 13))

# 1) P 历史 CSV 按钮（history-head）
edits.append(("P-history-csv-btn",
'''      <button type="button" id="exportHistoryBtn" class="btn btn-secondary btn-small" data-i18n="history.export">导出历史</button>
      <button type="button" id="importHistoryBtn" class="btn btn-secondary btn-small" data-i18n="history.import">导入历史</button>''',
'''      <button type="button" id="exportHistoryBtn" class="btn btn-secondary btn-small" data-i18n="history.export">导出历史</button>
      <button type="button" id="exportHistoryCsvBtn" class="btn btn-secondary btn-small" data-i18n="history.exportCsv">导出历史CSV</button>
      <button type="button" id="importHistoryBtn" class="btn btn-secondary btn-small" data-i18n="history.import">导入历史</button>''', 1))

# 2) Q 详情输出名 dd -> span + 复制按钮
edits.append(("Q-detail-name",
'''        <dt data-i18n="detail.outputName">输出文件</dt><dd id="detailOutputName"></dd>''',
'''        <dt data-i18n="detail.outputName">输出文件</dt><dd id="detailOutputName" class="detail-copy-dd"><span id="detailOutputNameText"></span><button type="button" id="detailCopyNameBtn" class="btn btn-text btn-small detail-copy-btn" data-i18n="detail.copyName">复制文件名</button></dd>''', 1))

# 3) Q 详情 SHA dd -> span + 复制按钮
edits.append(("Q-detail-sha",
'''        <dt data-i18n="detail.sha256">SHA-256 指纹</dt><dd id="detailSha256" class="detail-sha256"></dd>''',
'''        <dt data-i18n="detail.sha256">SHA-256 指纹</dt><dd class="detail-sha256 detail-copy-dd"><span id="detailSha256"></span><button type="button" id="detailCopyShaBtn" class="btn btn-text btn-small detail-copy-btn" data-i18n="detail.copySha">复制SHA</button></dd>''', 1))

# 4) N 配置预览弹窗（插在 globalError 段落之前，即 envCheckModal 之后）
edits.append(("N-config-preview-modal",
'''  <p id="globalError" class="global-error" role="alert" hidden></p>''',
'''  <div id="configPreviewModal" class="modal-overlay config-preview-modal" hidden>
    <div class="modal-dialog" role="dialog" aria-modal="true" aria-labelledby="configPreviewTitle">
      <div class="modal-head">
        <h2 id="configPreviewTitle" data-i18n="config.previewTitle">导入配置预览</h2>
        <button type="button" id="configPreviewClose" class="btn btn-secondary btn-small" data-i18n="btn.close">关闭</button>
      </div>
      <p class="config-preview-intro" data-i18n="config.previewIntro">请确认以下将应用的配置摘要；确认前不会修改当前设置。</p>
      <ul id="configPreviewBody" class="config-preview-list"></ul>
      <div class="modal-foot config-preview-foot">
        <button type="button" id="configPreviewCancel" class="btn btn-secondary" data-i18n="config.previewCancel">取消</button>
        <button type="button" id="configPreviewConfirm" class="btn btn-primary" data-i18n="config.previewConfirm">确认导入</button>
      </div>
    </div>
  </div>

  <p id="globalError" class="global-error" role="alert" hidden></p>''', 1))

# 5) X 队列清理按钮（file-tools，clearBtn 之前）
edits.append(("X-clean-done-btn",
'''          <button type="button" id="clearBtn" class="btn btn-text-danger" data-i18n="btn.clear">清空</button>''',
'''          <button type="button" id="cleanDoneFilesBtn" class="btn btn-text btn-small" data-i18n="file.cleanDone" title="从队列移除已成功生成的输入文件（不删除磁盘文件、不影响结果）">清理已完成</button>
          <button type="button" id="clearBtn" class="btn btn-text-danger" data-i18n="btn.clear">清空</button>''', 1))

# 6) J 预览导出 PNG 按钮（previewControls，zoomReset 之后）
edits.append(("J-preview-export-btn",
'''        <button type="button" id="previewZoomResetBtn" class="btn btn-secondary btn-small" data-i18n="img.zoomReset">复位</button>
      </div>''',
'''        <button type="button" id="previewZoomResetBtn" class="btn btn-secondary btn-small" data-i18n="img.zoomReset">复位</button>
        <button type="button" id="previewExportPngBtn" class="btn btn-secondary btn-small" data-i18n="preview.exportPng">导出预览PNG</button>
      </div>''', 1))

# 7) CSS（v1.26 媒体查询行之后、</style> 之前）
css_anchor = '''@media (max-width:640px){.detail-nav{margin-left:0;width:100%;}.detail-nav-label{flex:1;}}
</style>'''
css_new = '''@media (max-width:640px){.detail-nav{margin-left:0;width:100%;}.detail-nav-label{flex:1;}}
/* ===== v1.27.0 历史CSV/详情复制/配置预览/队列清理/预览导出 ===== */
.history-delete-btn{margin-left:8px;padding:2px 8px;font-size:12px;line-height:1.4;}
.history-item{display:flex;align-items:flex-start;justify-content:space-between;gap:10px;}
.history-main{min-width:0;flex:1;}
.detail-copy-dd{display:flex;align-items:center;gap:8px;flex-wrap:wrap;}
.detail-copy-dd .detail-sha256{flex:1;min-width:0;word-break:break-all;}
.detail-copy-btn{flex:0 0 auto;}
.config-preview-intro{margin:0 0 10px;color:var(--ink-soft);font-size:13px;line-height:1.6;}
.config-preview-list{list-style:none;margin:0 0 12px;padding:0;display:flex;flex-direction:column;gap:8px;max-height:50vh;overflow:auto;}
.config-preview-item{display:flex;gap:10px;align-items:flex-start;padding:9px 12px;border:1px solid var(--rule);border-radius:10px;background:var(--sheet);}
.config-preview-dot{flex:0 0 auto;width:10px;height:10px;border-radius:50%;margin-top:5px;background:var(--ink-soft);}
.config-preview-item.is-ok .config-preview-dot{background:var(--verified);}
.config-preview-item.is-warn .config-preview-dot{background:var(--caution);}
.config-preview-item.is-bad .config-preview-dot{background:var(--seal);}
.config-preview-main{min-width:0;flex:1;}
.config-preview-name{font-weight:600;font-size:13px;color:var(--ink);}
.config-preview-value{font-size:12px;color:var(--ink-soft);margin-top:2px;word-break:break-all;}
.config-preview-foot{display:flex;justify-content:flex-end;gap:10px;margin-top:4px;}
@media (max-width:640px){.config-preview-foot{flex-direction:column-reverse;}.config-preview-foot .btn{width:100%;}}
</style>'''
edits.append(("CSS-v127", css_anchor, css_new, 1))

# 8) zh i18n 键（锚定 zh history.export 行）
zh_anchor = "'history.export': '导出历史',"
zh_block = ''''history.export': '导出历史',
  'history.exportCsv': '导出历史CSV',
  'history.delete': '删除',
  'history.deleteAria': '删除该条运行历史',
  'history.deleteConfirm': '确定删除这条运行历史吗？此操作仅删除本机摘要，不可恢复。',
  'history.deleted': '已删除该条历史',
  'history.csvEmpty': '暂无运行历史可导出',
  'detail.copySha': '复制SHA',
  'detail.copyName': '复制文件名',
  'detail.copiedSha': 'SHA-256 已复制',
  'detail.copiedName': '输出文件名已复制',
  'detail.copyEmpty': '暂无可复制内容',
  'config.previewTitle': '导入配置预览',
  'config.previewIntro': '请确认以下将应用的配置摘要；确认前不会修改当前设置。',
  'config.previewConfirm': '确认导入',
  'config.previewCancel': '取消',
  'config.previewSectionLang': '语言',
  'config.previewSectionDpi': '输出 DPI',
  'config.previewSectionWm': '水印',
  'config.previewSectionName': '命名',
  'config.previewSectionPresets': '自定义水印预设',
  'config.previewOk': '有效',
  'config.previewWarn': '将忽略',
  'config.previewError': '无效',
  'config.previewMissing': '未包含该段',
  'file.cleanDone': '清理已完成',
  'file.cleanDoneTitle': '从队列移除已成功生成的输入文件（不删除磁盘文件、不影响结果）',
  'file.cleanDoneConfirm': '将从队列移除 {n} 个已成功生成的输入文件。\\n仅移除队列条目，不会删除磁盘文件，也不会删除已生成结果。是否继续？',
  'file.cleanDoneNone': '没有可清理的已成功输入文件',
  'file.cleanDoneDone': '已从队列移除 {n} 个已完成文件',
  'preview.exportPng': '导出预览PNG',
  'preview.exported': '预览图已导出',
  'preview.exportFail': '预览图导出失败',
  'preview.exportEmpty': '暂无预览图可导出','''
edits.append(("i18n-zh", zh_anchor, zh_block, 1))

# 9) en i18n 键（锚定 en history.export 行）
en_anchor = "'history.export': 'Export history',"
en_block = ''''history.export': 'Export history',
  'history.exportCsv': 'Export history CSV',
  'history.delete': 'Delete',
  'history.deleteAria': 'Delete this run record',
  'history.deleteConfirm': 'Delete this run record? This only removes the local summary and cannot be undone.',
  'history.deleted': 'Record deleted',
  'history.csvEmpty': 'No run history to export',
  'detail.copySha': 'Copy SHA',
  'detail.copyName': 'Copy name',
  'detail.copiedSha': 'SHA-256 copied',
  'detail.copiedName': 'Output file name copied',
  'detail.copyEmpty': 'Nothing to copy',
  'config.previewTitle': 'Preview imported configuration',
  'config.previewIntro': 'Review the configuration summary below. Nothing is applied until you confirm.',
  'config.previewConfirm': 'Confirm import',
  'config.previewCancel': 'Cancel',
  'config.previewSectionLang': 'Language',
  'config.previewSectionDpi': 'Output DPI',
  'config.previewSectionWm': 'Watermark',
  'config.previewSectionName': 'Naming',
  'config.previewSectionPresets': 'Custom watermark presets',
  'config.previewOk': 'Valid',
  'config.previewWarn': 'Will be ignored',
  'config.previewError': 'Invalid',
  'config.previewMissing': 'Section absent',
  'file.cleanDone': 'Clean finished',
  'file.cleanDoneTitle': 'Remove succeeded input files from the queue (disk files and results are kept)',
  'file.cleanDoneConfirm': 'Remove {n} succeeded input files from the queue?\\nOnly queue entries are removed; disk files and generated results are kept. Continue?',
  'file.cleanDoneNone': 'No succeeded input files to clean',
  'file.cleanDoneDone': 'Removed {n} finished files from queue',
  'preview.exportPng': 'Export preview PNG',
  'preview.exported': 'Preview PNG exported',
  'preview.exportFail': 'Failed to export preview PNG',
  'preview.exportEmpty': 'No preview to export','''
edits.append(("i18n-en", en_anchor, en_block, 1))

# ---- 事务执行 ----
for name, old, new, exp in edits:
    cnt = s.count(old)
    if cnt != exp:
        print(f"[FAIL] {name}: expected {exp}, got {cnt}")
        sys.exit(1)
    s = s.replace(old, new)
    print(f"[ok] {name}")

open(PATH, "w", encoding="utf-8").write(s)
print("written. bytes:", len(s.encode("utf-8")), "sha256:", hashlib.sha256(s.encode("utf-8")).hexdigest())
