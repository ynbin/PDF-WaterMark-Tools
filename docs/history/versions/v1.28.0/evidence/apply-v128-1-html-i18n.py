# -*- coding: utf-8 -*-
"""v1.28.0 阶段1：版本号、HTML DOM、CSS、zh/en i18n。事务式：全部锚点计数断言通过后一次性写回。"""
import sys, io
PATH = "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
s = io.open(PATH, encoding="utf-8").read()
orig = s
edits = []

def add(label, old, new, expect=1):
    edits.append((label, old, new, expect))

# 0) 版本号全局递增（14 处）
add("version-bump", "v1.27.0", "v1.28.0", 14)

# 1) C 水印字数统计/预警 DOM（wm.textHint 后）
add("C-wm-text-meta",
    '<small data-i18n="wm.textHint">文字会斜向平铺在每一页上</small>',
    '<small data-i18n="wm.textHint">文字会斜向平铺在每一页上</small>\n'
    '          <div class="wm-text-meta">\n'
    '            <span id="wmTextCount" class="wm-text-count" aria-live="polite"></span>\n'
    '            <span id="wmTextWarn" class="wm-text-warn" hidden></span>\n'
    '          </div>', 1)

# 2) A 结果区可聚焦（焦点管理）
add("A-results-tabindex",
    '<div id="results" class="results" hidden>',
    '<div id="results" class="results" hidden tabindex="-1" data-i18n-aria="results.sectionAria">', 1)

# 3) E 历史筛选工具条（history-head 闭合后、historyStats 前）
add("E-history-filter-bar",
    '      <button type="button" id="clearHistoryBtn" class="btn btn-secondary btn-small" data-i18n="history.clear">清空历史</button>\n'
    '    </div>\n'
    '    <div id="historyStats" class="history-stats" aria-live="polite"></div>',
    '      <button type="button" id="clearHistoryBtn" class="btn btn-secondary btn-small" data-i18n="history.clear">清空历史</button>\n'
    '    </div>\n'
    '    <div class="history-filter-bar">\n'
    '      <select id="historyFilter" class="history-filter-select" data-i18n-aria="history.filterAria" aria-label="历史状态筛选">\n'
    '        <option value="all" data-i18n="history.filterAll">全部状态</option>\n'
    '        <option value="success" data-i18n="history.filterSuccess">仅成功</option>\n'
    '        <option value="failed" data-i18n="history.filterFailed">仅失败</option>\n'
    '        <option value="cancelled" data-i18n="history.filterCancelled">仅取消</option>\n'
    '      </select>\n'
    '      <input id="historySearch" type="search" class="history-search" data-i18n-placeholder="history.searchPlaceholder" placeholder="搜索版本 / 时间 / ZIP">\n'
    '    </div>\n'
    '    <div id="historyStats" class="history-stats" aria-live="polite"></div>', 1)

# 4) B 详情弹窗底部下载按钮（detail.error 的 </dl> 后）
add("B-detail-download",
    '<dt data-i18n="detail.error">错误或说明</dt><dd id="detailError" class="detail-error"></dd>\n'
    '      </dl>\n'
    '    </div>\n'
    '  </div>\n\n'
    '  <div id="envCheckModal"',
    '<dt data-i18n="detail.error">错误或说明</dt><dd id="detailError" class="detail-error"></dd>\n'
    '      </dl>\n'
    '      <div class="modal-foot detail-foot">\n'
    '        <a id="detailDownloadBtn" class="btn btn-secondary" download hidden data-i18n="detail.download">下载此结果</a>\n'
    '      </div>\n'
    '    </div>\n'
    '  </div>\n\n'
    '  <div id="envCheckModal"', 1)

# 5) D 动效降级 + v1.28 少量样式（</style> 前）
css_anchor = '.config-preview-item.is-missing .config-preview-dot{background:var(--ink-soft);}\n</style>'
css_new = (
    '.config-preview-item.is-missing .config-preview-dot{background:var(--ink-soft);}\n'
    '/* ===== v1.28.0 无障碍动效降级与新增控件样式 ===== */\n'
    '@media (prefers-reduced-motion: reduce){\n'
    '  *,*::before,*::after{animation-duration:.001ms !important;animation-iteration-count:1 !important;transition-duration:.001ms !important;scroll-behavior:auto !important;}\n'
    '}\n'
    '.wm-text-meta{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem;margin-top:.35rem;}\n'
    '.wm-text-count{font-size:.78rem;color:var(--ink-soft);font-variant-numeric:tabular-nums;}\n'
    '.wm-text-count.is-warn{color:var(--caution);font-weight:600;}\n'
    '.wm-text-warn{font-size:.78rem;color:var(--caution);}\n'
    '.detail-foot{display:flex;justify-content:flex-end;margin-top:.9rem;padding-top:.8rem;border-top:1px solid var(--rule);}\n'
    '.history-filter-bar{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;margin:.6rem 0 .4rem;}\n'
    '.history-filter-select{max-width:10rem;}\n'
    '.history-search{flex:1 1 12rem;min-width:10rem;}\n'
    '</style>'
)
add("css-v128", css_anchor, css_new, 1)

# 6) zh i18n（最后一个键 detail.randomPassword 后插入）
zh_anchor = "      'detail.randomPassword': '随机权限密码（所有者，仅本次显示）'\n    }"
zh_new = (
    "      'detail.randomPassword': '随机权限密码（所有者，仅本次显示）',\n"
    "      'wm.textCount': '{n}/{max} 字',\n"
    "      'wm.textLongWarn': '文字较长，斜向平铺可能溢出，建议缩短或减小字号',\n"
    "      'detail.download': '下载此结果',\n"
    "      'results.sectionAria': '处理结果区',\n"
    "      'history.filterAria': '历史状态筛选',\n"
    "      'history.filterAll': '全部状态',\n"
    "      'history.filterSuccess': '仅成功',\n"
    "      'history.filterFailed': '仅失败',\n"
    "      'history.filterCancelled': '仅取消',\n"
    "      'history.searchPlaceholder': '搜索版本 / 时间 / ZIP',\n"
    "      'history.filterEmpty': '没有符合筛选条件的历史记录'\n"
    "    }"
)
add("i18n-zh", zh_anchor, zh_new, 1)

# 7) en i18n
en_anchor = "      'detail.randomPassword': 'Random permission password (owner; shown this session only)'\n    }"
en_new = (
    "      'detail.randomPassword': 'Random permission password (owner; shown this session only)',\n"
    "      'wm.textCount': '{n}/{max} chars',\n"
    "      'wm.textLongWarn': 'Long text may overflow when tiled; consider shortening it or reducing the font size.',\n"
    "      'detail.download': 'Download this result',\n"
    "      'results.sectionAria': 'Processing results',\n"
    "      'history.filterAria': 'Filter run history by status',\n"
    "      'history.filterAll': 'All statuses',\n"
    "      'history.filterSuccess': 'Succeeded',\n"
    "      'history.filterFailed': 'Failed',\n"
    "      'history.filterCancelled': 'Cancelled',\n"
    "      'history.searchPlaceholder': 'Search version / time / ZIP',\n"
    "      'history.filterEmpty': 'No history records match the current filter'\n"
    "    }"
)
add("i18n-en", en_anchor, en_new, 1)

# 事务执行
for label, old, new, expect in edits:
    cnt = s.count(old)
    if cnt != expect:
        print(f"[ABORT] {label}: expected {expect} occurrence(s), found {cnt}")
        sys.exit(1)
    s = s.replace(old, new, 1)
    print(f"[OK] {label}")

if s == orig:
    print("[ABORT] no change"); sys.exit(1)
io.open(PATH, "w", encoding="utf-8").write(s)
print("phase1 written, bytes:", len(s.encode("utf-8")))
