# -*- coding: utf-8 -*-
"""v1.28.0 阶段2：应用主脚本 JS 逻辑（C/B/A/E）。事务式锚点断言。"""
import sys, io
PATH = "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
s = io.open(PATH, encoding="utf-8").read()
orig = s
edits = []
def add(label, old, new, expect=1):
    edits.append((label, old, new, expect))

# ---- el 缓存 ----
add("el-wm-count",
    "    wmText: document.getElementById('wmText'),\n",
    "    wmText: document.getElementById('wmText'),\n"
    "    wmTextCount: document.getElementById('wmTextCount'),\n"
    "    wmTextWarn: document.getElementById('wmTextWarn'),\n")

add("el-detail-download",
    "    detailCopyShaBtn: document.getElementById('detailCopyShaBtn'),\n",
    "    detailCopyShaBtn: document.getElementById('detailCopyShaBtn'),\n"
    "    detailDownloadBtn: document.getElementById('detailDownloadBtn'),\n")

add("el-history-filter",
    "    exportHistoryCsvBtn: document.getElementById('exportHistoryCsvBtn'),\n",
    "    exportHistoryCsvBtn: document.getElementById('exportHistoryCsvBtn'),\n"
    "    historyFilter: document.getElementById('historyFilter'),\n"
    "    historySearch: document.getElementById('historySearch'),\n")

# ---- state 新增筛选会话状态 ----
add("state-history-filter",
    "    history: [],\n",
    "    history: [],\n"
    "    historyFilter: 'all',\n"
    "    historyQuery: '',\n")

# ---- C: updateWmTextCount 函数（置于 onParamChange 前）----
add("C-fn",
    "  function onParamChange() {",
    "  var WM_TEXT_SOFT_LIMIT = 60;\n"
    "  function updateWmTextCount() {\n"
    "    if (!el.wmText || !el.wmTextCount) return;\n"
    "    var n = el.wmText.value.length;\n"
    "    el.wmTextCount.textContent = tr('wm.textCount', { n: n, max: 120 });\n"
    "    var long = n > WM_TEXT_SOFT_LIMIT;\n"
    "    el.wmTextCount.classList.toggle('is-warn', long);\n"
    "    if (el.wmTextWarn) el.wmTextWarn.hidden = !long;\n"
    "  }\n\n"
    "  function onParamChange() {")

# ---- C: onParamChange 首行调用 ----
add("C-onparam",
    "      markWmPresetCustom();\n      persistWmSettings();",
    "      updateWmTextCount();\n      markWmPresetCustom();\n      persistWmSettings();")

# ---- C: applyWmSettings 恢复后刷新计数 ----
add("C-apply",
    "    el.wmText.value = settings.text;\n",
    "    el.wmText.value = settings.text;\n"
    "    updateWmTextCount();\n")

# ---- C: 初始化 restoreWmSettings 后刷新 ----
add("C-init",
    "  restoreWmSettings();\n  restoreNameSettings();",
    "  restoreWmSettings();\n  updateWmTextCount();\n  restoreNameSettings();")

# ---- B: populateResultDetail 下载按钮显隐 ----
add("B-populate",
    "    el.detailError.textContent = item.error || tr('detail.none');\n  }",
    "    el.detailError.textContent = item.error || tr('detail.none');\n"
    "    if (el.detailDownloadBtn) {\n"
    "      if (item.ok && item.blobUrl) {\n"
    "        el.detailDownloadBtn.hidden = false;\n"
    "        el.detailDownloadBtn.href = item.blobUrl;\n"
    "        el.detailDownloadBtn.setAttribute('download', safeDownloadName(item.name));\n"
    "      } else {\n"
    "        el.detailDownloadBtn.hidden = true;\n"
    "        el.detailDownloadBtn.removeAttribute('href');\n"
    "      }\n"
    "    }\n"
    "  }")

# ---- A: prefersReducedMotion + scrollResultsIntoView（generate 前）----
add("A-fn",
    "  async function generate() {",
    "  function prefersReducedMotion() {\n"
    "    return !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);\n"
    "  }\n"
    "  function scrollResultsIntoView() {\n"
    "    if (!state.results.length || !el.results || el.results.hidden) return;\n"
    "    try {\n"
    "      el.results.scrollIntoView({ block: 'start', behavior: prefersReducedMotion() ? 'auto' : 'smooth' });\n"
    "    } catch (e) {\n"
    "      try { el.results.scrollIntoView(); } catch (e2) {}\n"
    "    }\n"
    "    var ae = document.activeElement;\n"
    "    if (!ae || ae === document.body || ae === el.runBtn) {\n"
    "      try { el.results.focus({ preventScroll: true }); } catch (e) { try { el.results.focus(); } catch (e2) {} }\n"
    "    }\n"
    "  }\n\n"
    "  async function generate() {")

# ---- A: generate 收尾 renderResults 后调用 ----
add("A-generate-call",
    "    renderResults();\n    if (cancelled && !state.results.length) el.results.hidden = true;",
    "    renderResults();\n    scrollResultsIntoView();\n    if (cancelled && !state.results.length) el.results.hidden = true;")

# ---- E: historyStatusOf + getFilteredHistory（renderRunHistory 前）----
add("E-fn",
    "  function renderRunHistory() {",
    "  function historyStatusOf(item) {\n"
    "    if (item && item.cancelled) return 'cancelled';\n"
    "    if (item && Number(item.failed) > 0) return 'failed';\n"
    "    return 'success';\n"
    "  }\n"
    "  function getFilteredHistory() {\n"
    "    var q = String(state.historyQuery || '').trim().toLowerCase();\n"
    "    return state.history.filter(function (item) {\n"
    "      if (state.historyFilter && state.historyFilter !== 'all' && historyStatusOf(item) !== state.historyFilter) return false;\n"
    "      if (!q) return true;\n"
    "      var hay = [\n"
    "        item.version || '', item.zipName || '', item.trigger || '',\n"
    "        formatHistoryTime(item.finishedAt || item.startedAt),\n"
    "        item.ok, item.total, item.failed, item.skipped\n"
    "      ].join(' ').toLowerCase();\n"
    "      return hay.indexOf(q) >= 0;\n"
    "    });\n"
    "  }\n\n"
    "  function renderRunHistory() {")

# ---- E: renderRunHistory 使用过滤结果 + 空筛选态 ----
add("E-render",
    "    if (!state.history.length) {\n"
    "      var empty = document.createElement('div');\n"
    "      empty.className = 'history-empty';\n"
    "      empty.textContent = tr('history.empty');\n"
    "      el.historyList.appendChild(empty);\n"
    "      return;\n"
    "    }\n"
    "    state.history.forEach(function (item) {",
    "    var filteredHistory = getFilteredHistory();\n"
    "    if (!state.history.length) {\n"
    "      var empty = document.createElement('div');\n"
    "      empty.className = 'history-empty';\n"
    "      empty.textContent = tr('history.empty');\n"
    "      el.historyList.appendChild(empty);\n"
    "      return;\n"
    "    }\n"
    "    if (!filteredHistory.length) {\n"
    "      var filterEmpty = document.createElement('div');\n"
    "      filterEmpty.className = 'history-empty';\n"
    "      filterEmpty.textContent = tr('history.filterEmpty');\n"
    "      el.historyList.appendChild(filterEmpty);\n"
    "      return;\n"
    "    }\n"
    "    filteredHistory.forEach(function (item) {")

# ---- E: bindEvents 绑定筛选/搜索 ----
add("E-bind",
    "    if (el.exportHistoryCsvBtn) el.exportHistoryCsvBtn.addEventListener('click', exportRunHistoryCsv);\n",
    "    if (el.exportHistoryCsvBtn) el.exportHistoryCsvBtn.addEventListener('click', exportRunHistoryCsv);\n"
    "    if (el.historyFilter) el.historyFilter.addEventListener('change', function () {\n"
    "      state.historyFilter = el.historyFilter.value || 'all';\n"
    "      renderRunHistory();\n"
    "    });\n"
    "    if (el.historySearch) el.historySearch.addEventListener('input', function () {\n"
    "      state.historyQuery = el.historySearch.value || '';\n"
    "      renderRunHistory();\n"
    "    });\n")

for label, old, new, expect in edits:
    cnt = s.count(old)
    if cnt != expect:
        print(f"[ABORT] {label}: expected {expect}, found {cnt}")
        sys.exit(1)
    s = s.replace(old, new, 1)
    print(f"[OK] {label}")

if s == orig:
    print("[ABORT] no change"); sys.exit(1)
io.open(PATH, "w", encoding="utf-8").write(s)
print("phase2 written, bytes:", len(s.encode("utf-8")))
