#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.22.0 -> v1.23.0 事务性断言补丁：每组 old 命中数必须等于 expected，否则不写回。"""
import sys

P = "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
src = open(P, encoding="utf-8").read()

groups = []

def G(name, old, new, exp=1):
    groups.append((name, old, new, exp))

# ---------- G0 版本号（4 处运行值） ----------
G("version", "v1.22.0", "v1.23.0", 4)

# ---------- G1 CSS ----------
G("css", "</style>", """/* ===== v1.23.0 结果排序 / 占位符助手 / 角度预设 / 体检去重 ===== */
.placeholder-chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px;}
.placeholder-chip{font-family:var(--mono);font-size:11px;line-height:1;padding:4px 8px;border:1px solid var(--rule);background:var(--sheet);color:var(--ink-soft);cursor:pointer;border-radius:0;}
.placeholder-chip:hover{border-color:var(--seal);color:var(--seal);}
.placeholder-chip:focus-visible{outline:2px solid var(--seal);outline-offset:1px;}
.angle-presets{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px;}
.angle-preset-btn{font-family:var(--mono);font-size:11px;line-height:1;padding:4px 9px;border:1px solid var(--rule);background:var(--sheet);color:var(--ink-soft);cursor:pointer;border-radius:0;}
.angle-preset-btn:hover{border-color:var(--seal);color:var(--seal);}
.angle-preset-btn.is-active{background:var(--seal);border-color:var(--seal);color:#fff;}
.angle-preset-btn:disabled{opacity:.5;cursor:not-allowed;}
.queue-dedupe-btn{margin-top:8px;}
:root[data-theme="dark"] .placeholder-chip,:root[data-theme="dark"] .angle-preset-btn{background:#20282F;color:var(--ink);}
</style>""", 1)

# ---------- G2 结果排序下拉 ----------
G("html-result-sort",
"""        <select id="resultFilter" class="result-filter-select" data-i18n-aria="result.filterAria" aria-label="结果筛选">
          <option value="all" data-i18n="result.filterAll">全部结果</option>
          <option value="ok" data-i18n="result.filterOk">仅成功</option>
          <option value="fail" data-i18n="result.filterFail">仅失败</option>
        </select>""",
"""        <select id="resultFilter" class="result-filter-select" data-i18n-aria="result.filterAria" aria-label="结果筛选">
          <option value="all" data-i18n="result.filterAll">全部结果</option>
          <option value="ok" data-i18n="result.filterOk">仅成功</option>
          <option value="fail" data-i18n="result.filterFail">仅失败</option>
        </select>
        <select id="resultSort" class="result-filter-select" data-i18n-aria="result.sortAria" aria-label="结果排序">
          <option value="order" data-i18n="result.sortOrder">生成顺序</option>
          <option value="nameAsc" data-i18n="result.sortNameAsc">名称 A–Z</option>
          <option value="nameDesc" data-i18n="result.sortNameDesc">名称 Z–A</option>
          <option value="sizeDesc" data-i18n="result.sortSizeDesc">体积从大到小</option>
          <option value="durationDesc" data-i18n="result.sortDurationDesc">耗时从多到少</option>
          <option value="failFirst" data-i18n="result.sortFailFirst">失败优先</option>
        </select>""", 1)

# 注：#resultSummary 在 v1.22 已带 aria-live="polite"，无需 G3。

# ---------- G4 resultList role ----------
G("html-resultlist-role",
'      <div id="resultList" class="result-list"></div>',
'      <div id="resultList" class="result-list" role="list"></div>', 1)

# ---------- G5 水印占位符 chips ----------
G("html-wm-chips",
"""          <small data-i18n="wm.textHint">文字会斜向平铺在每一页上</small>
          <em class="err" id="err-text"></em>""",
"""          <small data-i18n="wm.textHint">文字会斜向平铺在每一页上</small>
          <div class="placeholder-chips" id="wmPlaceholderChips" role="group" data-i18n-aria="wm.placeholderLabel" aria-label="水印占位符快捷插入">
            <button type="button" class="placeholder-chip" data-insert="{date}">{date}</button>
            <button type="button" class="placeholder-chip" data-insert="{time}">{time}</button>
            <button type="button" class="placeholder-chip" data-insert="{index}">{index}</button>
            <button type="button" class="placeholder-chip" data-insert="{original}">{original}</button>
            <button type="button" class="placeholder-chip" data-insert="{name}">{name}</button>
          </div>
          <em class="err" id="err-text"></em>""", 1)

# ---------- G6 角度预设 ----------
G("html-angle-presets",
"""          <small data-i18n="wm.angleHint">45 为常用斜向平铺</small>
          <em class="err" id="err-angle"></em>""",
"""          <small data-i18n="wm.angleHint">45 为常用斜向平铺</small>
          <div class="angle-presets" id="wmAnglePresets" role="group" data-i18n-aria="wm.anglePresetLabel" aria-label="水印角度快捷设置">
            <button type="button" class="angle-preset-btn" data-angle="0" aria-pressed="false">0°</button>
            <button type="button" class="angle-preset-btn" data-angle="45" aria-pressed="false">45°</button>
            <button type="button" class="angle-preset-btn" data-angle="-45" aria-pressed="false">-45°</button>
            <button type="button" class="angle-preset-btn" data-angle="90" aria-pressed="false">90°</button>
          </div>
          <em class="err" id="err-angle"></em>""", 1)

# ---------- G7 命名占位符 chips ----------
G("html-name-chips",
"""          <small data-i18n="name.pdfHint">支持 {original}（原文件名，不含扩展名）、{name}（同名主名）、{ext}（原扩展名，含点，如 .pdf）、{date}、{time}、{index}（序号，可写 {index:03d}）、{wm}；子目录自动保留；输出统一 .pdf，重复扩展名自动去重</small>
          <em class="err" id="err-pdfNameTemplate"></em>""",
"""          <small data-i18n="name.pdfHint">支持 {original}（原文件名，不含扩展名）、{name}（同名主名）、{ext}（原扩展名，含点，如 .pdf）、{date}、{time}、{index}（序号，可写 {index:03d}）、{wm}；子目录自动保留；输出统一 .pdf，重复扩展名自动去重</small>
          <div class="placeholder-chips" id="namePlaceholderChips" role="group" data-i18n-aria="name.placeholderLabel" aria-label="文件名占位符快捷插入">
            <button type="button" class="placeholder-chip" data-insert="{original}">{original}</button>
            <button type="button" class="placeholder-chip" data-insert="{name}">{name}</button>
            <button type="button" class="placeholder-chip" data-insert="{ext}">{ext}</button>
            <button type="button" class="placeholder-chip" data-insert="{date}">{date}</button>
            <button type="button" class="placeholder-chip" data-insert="{time}">{time}</button>
            <button type="button" class="placeholder-chip" data-insert="{index}">{index}</button>
            <button type="button" class="placeholder-chip" data-insert="{wm}">{wm}</button>
          </div>
          <em class="err" id="err-pdfNameTemplate"></em>""", 1)

# ---------- G8-G11 el 缓存 ----------
G("el-resultSort",
"    resultFilter: document.getElementById('resultFilter'),",
"    resultFilter: document.getElementById('resultFilter'),\n    resultSort: document.getElementById('resultSort'),", 1)
G("el-wm-chips",
"    wmText: document.getElementById('wmText'),",
"    wmText: document.getElementById('wmText'),\n    wmPlaceholderChips: document.getElementById('wmPlaceholderChips'),", 1)
G("el-name-chips",
"    pdfNameTemplate: document.getElementById('pdfNameTemplate'),",
"    pdfNameTemplate: document.getElementById('pdfNameTemplate'),\n    namePlaceholderChips: document.getElementById('namePlaceholderChips'),", 1)
G("el-angle-presets",
"    wmAngle: document.getElementById('wmAngle'),",
"    wmAngle: document.getElementById('wmAngle'),\n    wmAnglePresets: document.getElementById('wmAnglePresets'),", 1)

# ---------- G12 state ----------
G("state-resultSort",
"    resultFilter: 'all',",
"    resultFilter: 'all',\n    resultSort: 'order',", 1)

# ---------- G13 常量 ----------
G("const-result-sort-key",
"  var RESULT_FILTER_STORAGE_KEY = 'wb-image-pdf-result-filter-v1';",
"  var RESULT_FILTER_STORAGE_KEY = 'wb-image-pdf-result-filter-v1';\n  var RESULT_SORT_STORAGE_KEY = 'wb-image-pdf-result-sort-v1';", 1)

# ---------- G14 偏好读写 ----------
G("prefs-result-sort",
"""  function saveResultFilterPreference() {
    try { window.localStorage.setItem(RESULT_FILTER_STORAGE_KEY, state.resultFilter); } catch (e) {}
  }""",
"""  function saveResultFilterPreference() {
    try { window.localStorage.setItem(RESULT_FILTER_STORAGE_KEY, state.resultFilter); } catch (e) {}
  }

  function loadResultSortPreference() {
    try {
      var saved = window.localStorage.getItem(RESULT_SORT_STORAGE_KEY);
      if (saved === 'order' || saved === 'nameAsc' || saved === 'nameDesc' ||
          saved === 'sizeDesc' || saved === 'durationDesc' || saved === 'failFirst') return saved;
    } catch (e) {}
    return 'order';
  }

  function saveResultSortPreference() {
    try { window.localStorage.setItem(RESULT_SORT_STORAGE_KEY, state.resultSort); } catch (e) {}
  }""", 1)

# ---------- G15 getVisibleResults 排序 ----------
G("get-visible-results-sort",
"""  function getVisibleResults() {
    var query = String(state.resultQuery || '').trim().toLowerCase();
    return state.results.filter(function (item) {
      if (state.resultFilter === 'ok' && !item.ok) return false;
      if (state.resultFilter === 'fail' && item.ok) return false;
      if (query) {
        var haystack = String(item.name || '') + ' ' + String(item.sourceName || '');
        if (haystack.toLowerCase().indexOf(query) < 0) return false;
      }
      return true;
    });
  }""",
"""  function getVisibleResults() {
    var query = String(state.resultQuery || '').trim().toLowerCase();
    var list = state.results.filter(function (item) {
      if (state.resultFilter === 'ok' && !item.ok) return false;
      if (state.resultFilter === 'fail' && item.ok) return false;
      if (query) {
        var haystack = String(item.name || '') + ' ' + String(item.sourceName || '');
        if (haystack.toLowerCase().indexOf(query) < 0) return false;
      }
      return true;
    });
    var sort = state.resultSort || 'order';
    if (sort === 'nameAsc') {
      list.sort(function (a, b) { return String(a.name || '').localeCompare(String(b.name || ''), 'zh-Hans-CN', { numeric: true, sensitivity: 'base' }); });
    } else if (sort === 'nameDesc') {
      list.sort(function (a, b) { return String(b.name || '').localeCompare(String(a.name || ''), 'zh-Hans-CN', { numeric: true, sensitivity: 'base' }); });
    } else if (sort === 'sizeDesc') {
      list.sort(function (a, b) { return (b.ok && b.bytes ? b.bytes.length : 0) - (a.ok && a.bytes ? a.bytes.length : 0); });
    } else if (sort === 'durationDesc') {
      list.sort(function (a, b) { return (b.durationMs || 0) - (a.durationMs || 0); });
    } else if (sort === 'failFirst') {
      list.sort(function (a, b) { return (a.ok ? 1 : 0) - (b.ok ? 1 : 0); });
    }
    return list;
  }""", 1)

# ---------- G16 结果行 role ----------
G("result-row-role",
"""      var row = document.createElement('div');
      row.className = 'result-row' + (item.skipped ? ' is-skipped' : '');""",
"""      var row = document.createElement('div');
      row.className = 'result-row' + (item.skipped ? ' is-skipped' : '');
      row.setAttribute('role', 'listitem');""", 1)

# ---------- G17 结果复选框 aria-label ----------
G("result-check-aria",
"        check.setAttribute('aria-label', tr('result.selectAll'));",
"        check.setAttribute('aria-label', tr('result.selectAria', { name: item.name }));", 1)

# ---------- G18 统计基于可见结果 ----------
G("result-stats-visible",
"""    var totalOutputBytes = state.results.reduce(function (sum, item) {
      return sum + (item.ok && item.bytes ? item.bytes.length : 0);
    }, 0);""",
"""    var totalOutputBytes = visibleResults.reduce(function (sum, item) {
      return sum + (item.ok && item.bytes ? item.bytes.length : 0);
    }, 0);""", 1)

# ---------- G19 运行中禁用 ----------
G("runstate-disable",
"""    if (el.resultFilter) el.resultFilter.disabled = state.running;
    if (el.resultSearch) el.resultSearch.disabled = state.running;""",
"""    if (el.resultFilter) el.resultFilter.disabled = state.running;
    if (el.resultSort) el.resultSort.disabled = state.running;
    if (el.resultSearch) el.resultSearch.disabled = state.running;
    if (el.wmAnglePresets) {
      Array.prototype.forEach.call(el.wmAnglePresets.querySelectorAll('button'), function (b) { b.disabled = state.running; });
    }""", 1)

# ---------- G20 updateSample 同步角度 active ----------
G("sample-sync-angle",
"""    el.sampleText.textContent = sample;
    el.sampleText.style.color = mixed;
  }""",
"""    el.sampleText.textContent = sample;
    el.sampleText.style.color = mixed;
    syncAnglePresetActive();
  }""", 1)

# ---------- G21 体检去重按钮 ----------
G("queue-dedupe-btn",
"""      duplicateLi.appendChild(duplicateName);
      duplicateLi.appendChild(duplicateMeta);
      el.queueHealthList.appendChild(duplicateLi);""",
"""      duplicateLi.appendChild(duplicateName);
      duplicateLi.appendChild(duplicateMeta);
      if (!state.running) {
        var dedupeBtn = document.createElement('button');
        dedupeBtn.type = 'button';
        dedupeBtn.className = 'btn btn-secondary btn-small queue-dedupe-btn';
        dedupeBtn.textContent = tr('queue.dedupeBtn');
        dedupeBtn.title = tr('queue.dedupeTitle');
        dedupeBtn.setAttribute('aria-label', tr('queue.dedupeBtn'));
        dedupeBtn.addEventListener('click', dedupeDuplicateSelection);
        duplicateLi.appendChild(dedupeBtn);
      }
      el.queueHealthList.appendChild(duplicateLi);""", 1)

# ---------- G22 新函数 ----------
NEW_FUNCS = """  function insertAtCursor(input, token) {
    if (!input || !token) return;
    input.focus();
    var start = (typeof input.selectionStart === 'number') ? input.selectionStart : input.value.length;
    var end = (typeof input.selectionEnd === 'number') ? input.selectionEnd : start;
    try {
      if (typeof input.setRangeText === 'function') {
        input.setRangeText(token, start, end, 'end');
      } else {
        input.value = input.value.slice(0, start) + token + input.value.slice(end);
        input.selectionStart = input.selectionEnd = start + token.length;
      }
    } catch (e) {
      input.value = input.value + token;
    }
    try { input.dispatchEvent(new Event('input', { bubbles: true })); } catch (e) {}
  }

  function syncAnglePresetActive() {
    var box = el.wmAnglePresets;
    if (!box || !el.wmAngle) return;
    var val = String(el.wmAngle.value == null ? '' : el.wmAngle.value).trim();
    Array.prototype.forEach.call(box.querySelectorAll('button[data-angle]'), function (btn) {
      var on = btn.getAttribute('data-angle') === val;
      btn.classList.toggle('is-active', on);
      btn.setAttribute('aria-pressed', on ? 'true' : 'false');
      btn.setAttribute('aria-label', tr('wm.anglePresetAria', { deg: btn.getAttribute('data-angle') }));
    });
  }

  function dedupeDuplicateSelection() {
    var health = state.queueHealth;
    if (!health || !health.items) { setStatus('queue.dedupeNoDuplicate', null, 'warn'); return; }
    var groups = {};
    var fpOrder = [];
    health.items.forEach(function (row) {
      if (row && row.fingerprint) {
        if (!groups[row.fingerprint]) { groups[row.fingerprint] = []; fpOrder.push(row.fingerprint); }
        groups[row.fingerprint].push(row.name);
      }
    });
    var extraNames = {};
    var firstNames = {};
    fpOrder.forEach(function (fp) {
      var names = groups[fp];
      if (names.length > 1) {
        firstNames[names[0]] = true;
        for (var i = 1; i < names.length; i++) extraNames[names[i]] = true;
      }
    });
    if (!Object.keys(extraNames).length) { setStatus('queue.dedupeNoDuplicate', null, 'warn'); return; }
    var hasAnySelection = Object.keys(state.selectedFiles).some(function (id) { return !!state.selectedFiles[id]; });
    var removed = 0;
    state.files.forEach(function (f) {
      var key = String(f.id);
      if (extraNames[f.name]) {
        if (state.selectedFiles[key]) { delete state.selectedFiles[key]; removed++; }
      } else if (!hasAnySelection) {
        state.selectedFiles[key] = true;
      }
    });
    if (hasAnySelection) {
      state.files.forEach(function (f) {
        var key = String(f.id);
        if (firstNames[f.name] && !state.selectedFiles[key]) { state.selectedFiles[key] = true; }
      });
    }
    renderFileList();
    updateSelectAllFilesState();
    updateNamePreview();
    updateRunState();
    renderQueueHealth();
    setStatus('queue.dedupeDone', { n: removed }, 'success');
  }

  function bindEvents() {"""
G("new-functions", "  function bindEvents() {", NEW_FUNCS, 1)

# ---------- G23 事件委托 ----------
G("bind-delegates",
"""    if (el.resultSearch) {
      el.resultSearch.addEventListener('input', function (e) {
        state.resultQuery = e.target.value || '';
        renderResults();
      });
    }""",
"""    if (el.resultSearch) {
      el.resultSearch.addEventListener('input', function (e) {
        state.resultQuery = e.target.value || '';
        renderResults();
      });
    }
    if (el.resultSort) {
      el.resultSort.addEventListener('change', function (e) {
        state.resultSort = e.target.value || 'order';
        saveResultSortPreference();
        renderResults();
      });
    }
    if (el.wmPlaceholderChips) {
      el.wmPlaceholderChips.addEventListener('click', function (e) {
        var btn = e.target.closest ? e.target.closest('button[data-insert]') : null;
        if (btn) insertAtCursor(el.wmText, btn.getAttribute('data-insert'));
      });
    }
    if (el.namePlaceholderChips) {
      el.namePlaceholderChips.addEventListener('click', function (e) {
        var btn = e.target.closest ? e.target.closest('button[data-insert]') : null;
        if (btn) insertAtCursor(el.pdfNameTemplate, btn.getAttribute('data-insert'));
      });
    }
    if (el.wmAnglePresets) {
      el.wmAnglePresets.addEventListener('click', function (e) {
        var btn = e.target.closest ? e.target.closest('button[data-angle]') : null;
        if (!btn || !el.wmAngle) return;
        el.wmAngle.value = btn.getAttribute('data-angle');
        try { el.wmAngle.dispatchEvent(new Event('input', { bubbles: true })); } catch (err) {}
      });
    }""", 1)

# ---------- G24 启动回填 ----------
G("init-result-sort",
"""  state.resultFilter = loadResultFilterPreference();
  if (el.resultFilter) el.resultFilter.value = state.resultFilter;""",
"""  state.resultFilter = loadResultFilterPreference();
  if (el.resultFilter) el.resultFilter.value = state.resultFilter;
  state.resultSort = loadResultSortPreference();
  if (el.resultSort) el.resultSort.value = state.resultSort;""", 1)

# ---------- G25 zh i18n ----------
G("i18n-zh-wm",
"      'wm.layoutHint': '平铺为斜向重复；居中单条仅在页面中央绘制一条',",
"""      'wm.layoutHint': '平铺为斜向重复；居中单条仅在页面中央绘制一条',
      'wm.placeholderLabel': '水印占位符快捷插入',
      'wm.placeholderInsert': '在水印文字光标处插入占位符',
      'wm.anglePresetLabel': '水印角度快捷设置',
      'wm.anglePresetAria': '设置水印角度为 {deg} 度',""", 1)
G("i18n-zh-name",
"      'name.pdfHint': '支持 {original}（原文件名，不含扩展名）、{name}（同名主名）、{ext}（原扩展名，含点，如 .pdf）、{date}、{time}、{index}（序号，可写 {index:03d}）、{wm}；子目录自动保留；输出统一 .pdf，重复扩展名自动去重',",
"""      'name.pdfHint': '支持 {original}（原文件名，不含扩展名）、{name}（同名主名）、{ext}（原扩展名，含点，如 .pdf）、{date}、{time}、{index}（序号，可写 {index:03d}）、{wm}；子目录自动保留；输出统一 .pdf，重复扩展名自动去重',
      'name.placeholderLabel': '文件名占位符快捷插入',
      'name.placeholderInsert': '在文件名模板光标处插入占位符',""", 1)
G("i18n-zh-result",
"      'result.filterAll': '全部结果',",
"""      'result.filterAll': '全部结果',
      'result.sortLabel': '结果排序',
      'result.sortAria': '结果列表排序方式',
      'result.sortOrder': '生成顺序',
      'result.sortNameAsc': '名称 A–Z',
      'result.sortNameDesc': '名称 Z–A',
      'result.sortSizeDesc': '体积从大到小',
      'result.sortDurationDesc': '耗时从多到少',
      'result.sortFailFirst': '失败优先',""", 1)
G("i18n-zh-selectaria",
"      'result.selectAll': '全选成功项',",
"""      'result.selectAll': '全选成功项',
      'result.selectAria': '选择结果 {name}',""", 1)
G("i18n-zh-queue",
"      'queue.contentDuplicateNoDelete': '不会自动删除',",
"""      'queue.contentDuplicateNoDelete': '不会自动删除',
      'queue.dedupeBtn': '仅保留首个参与生成（取消其余重复勾选）',
      'queue.dedupeTitle': '按内容指纹去重：只调整勾选状态，不会删除任何文件；重复组保留第一个，其余取消勾选',
      'queue.dedupeDone': '已按内容去重：取消 {n} 个重复文件的勾选（未删除文件）',
      'queue.dedupeNoDuplicate': '当前没有可去重的重复内容',""", 1)

# ---------- G26 en i18n ----------
G("i18n-en-wm",
"      'wm.layoutHint': 'Tiled repeats diagonally; centered draws one mark at page center',",
"""      'wm.layoutHint': 'Tiled repeats diagonally; centered draws one mark at page center',
      'wm.placeholderLabel': 'Watermark placeholder shortcuts',
      'wm.placeholderInsert': 'Insert a placeholder at the cursor in the watermark text',
      'wm.anglePresetLabel': 'Quick watermark angle',
      'wm.anglePresetAria': 'Set watermark angle to {deg} degrees',""", 1)
G("i18n-en-name",
"      'name.pdfHint': 'Supports {original} (source name without extension), {name} (same base name), {ext} (source extension with dot, e.g. .pdf), {date}, {time}, {index} (use {index:03d} for padding), {wm}; subfolders are preserved; output always ends with .pdf and duplicate extensions are removed automatically',",
"""      'name.pdfHint': 'Supports {original} (source name without extension), {name} (same base name), {ext} (source extension with dot, e.g. .pdf), {date}, {time}, {index} (use {index:03d} for padding), {wm}; subfolders are preserved; output always ends with .pdf and duplicate extensions are removed automatically',
      'name.placeholderLabel': 'Filename placeholder shortcuts',
      'name.placeholderInsert': 'Insert a placeholder at the cursor in the filename template',""", 1)
G("i18n-en-result",
"      'result.filterAll': 'All results',",
"""      'result.filterAll': 'All results',
      'result.sortLabel': 'Sort results',
      'result.sortAria': 'Result list sort order',
      'result.sortOrder': 'Generation order',
      'result.sortNameAsc': 'Name A–Z',
      'result.sortNameDesc': 'Name Z–A',
      'result.sortSizeDesc': 'Size large to small',
      'result.sortDurationDesc': 'Duration long to short',
      'result.sortFailFirst': 'Failures first',""", 1)
G("i18n-en-selectaria",
"      'result.selectAll': 'Select succeeded',",
"""      'result.selectAll': 'Select succeeded',
      'result.selectAria': 'Select result {name}',""", 1)
G("i18n-en-queue",
"      'queue.contentDuplicateNoDelete': 'Not deleted automatically',",
"""      'queue.contentDuplicateNoDelete': 'Not deleted automatically',
      'queue.dedupeBtn': 'Keep first only (uncheck other duplicates)',
      'queue.dedupeTitle': 'Deduplicate by content fingerprint: only changes checkboxes, never deletes files; keeps the first of each duplicate group and unchecks the rest',
      'queue.dedupeDone': 'Deduplicated by content: unchecked {n} duplicate file(s) (no files deleted)',
      'queue.dedupeNoDuplicate': 'No duplicate content to deduplicate',""", 1)

# ---------- 执行 ----------
for name, old, new, exp in groups:
    c = src.count(old)
    if c != exp:
        print("FAIL [%s] count=%d expected=%d" % (name, c, exp))
        sys.exit(1)
    src = src.replace(old, new)

open(P, "w", encoding="utf-8").write(src)
print("ALL OK: %d groups applied" % len(groups))
