#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v1.24.0 事务型补丁：在 v1.23.0 基线上组合实施 M/P/I/U/Z 五方案。
每组 (name, old, new, expected) 先断言命中数；全部通过后一次性写回，任一失败不写回。
仅操作项目根目录 pdf-watermark-tool.html；不触碰历史版本归档。
"""
import os, sys, shutil

ROOT = "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版"
TARGET = os.path.join(ROOT, "pdf-watermark-tool.html")
BACKUP = "/tmp/v124-build/before-v124.html"

PATCHES = []
def add(name, old, new, expected=1):
    PATCHES.append((name, old, new, expected))

# ---------- G01 版本号：4 处运行值（保留 1185 行 CSS 历史注释） ----------
add("G01a-appVersion",
    r'<span id="appVersion" class="app-version">v1.23.0</span>',
    r'<span id="appVersion" class="app-version">v1.24.0</span>')
add("G01b-runHistory-version",
    r"version: (el.appVersion && el.appVersion.textContent.trim()) || 'v1.23.0',",
    r"version: (el.appVersion && el.appVersion.textContent.trim()) || 'v1.24.0',")
add("G01c-zipManifest-version",
    r"appVersion: el.appVersion ? el.appVersion.textContent.trim() : 'v1.23.0',",
    r"appVersion: el.appVersion ? el.appVersion.textContent.trim() : 'v1.24.0',")
add("G01d-diagnostic-version",
    r"var version = el.appVersion ? el.appVersion.textContent.trim() : 'v1.23.0';",
    r"var version = el.appVersion ? el.appVersion.textContent.trim() : 'v1.24.0';")

# ---------- G02 converter：页范围解析辅助 + pdfToCanvases 签名 ----------
add("G02-pageRange-helpers",
r'''  async function pdfToCanvases(file, dpi, onProgress) {
    if (!global.pdfjsLib) throw cn(window.I18n.t('err.noPdfjs'));''',
r'''  function parsePageRange(range, total) {
    if (range === null || range === undefined) return null;
    var raw = String(range).trim();
    if (!raw || raw.toLowerCase() === 'all') return null;
    var selected = [];
    var seen = {};
    var parts = raw.split(/[,，\s]+/);
    for (var p = 0; p < parts.length; p++) {
      var token = parts[p];
      if (!token) continue;
      var m = token.match(/^(\d+)\s*[-–~至]\s*(\d+)$/);
      var start, end;
      if (m) { start = parseInt(m[1], 10); end = parseInt(m[2], 10); }
      else if (/^\d+$/.test(token)) { start = end = parseInt(token, 10); }
      else { throw cn(window.I18n.t('err.pageRangeInvalid')); }
      if (!isFinite(start) || !isFinite(end) || start < 1 || end < 1 || start > end) {
        throw cn(window.I18n.t('err.pageRangeInvalid'));
      }
      if (total && (start > total || end > total)) {
        throw cn(window.I18n.t('err.pageRangeOutOfRange', { total: total }));
      }
      for (var pg = start; pg <= end; pg++) { if (!seen[pg]) { seen[pg] = 1; selected.push(pg); } }
    }
    if (!selected.length) return null;
    selected.sort(function (a, b) { return a - b; });
    return selected;
  }
  function pageInRange(pageNo, selected) {
    if (!selected) return true;
    return selected.indexOf(pageNo) >= 0;
  }
  async function pdfToCanvases(file, dpi, onProgress, pageRange) {
    if (!global.pdfjsLib) throw cn(window.I18n.t('err.noPdfjs'));''')

# ---------- G03 pdfToCanvases 循环内跳过未选中页 ----------
add("G03-pdf-loop-filter",
r'''      var total = pdf.numPages;
      for (var i = 1; i <= total; i++) {
        var page = await pdf.getPage(i);''',
r'''      var total = pdf.numPages;
      var selectedPages = parsePageRange(pageRange, total);
      for (var i = 1; i <= total; i++) {
        if (!pageInRange(i, selectedPages)) { if (onProgress) onProgress(i, total); continue; }
        var page = await pdf.getPage(i);''')

# ---------- G04 fileToCanvases 签名与 pdf 分支透传 ----------
add("G04a-fileToCanvases-sig",
r'''  async function fileToCanvases(file, dpi, onProgress) {
    if (!file) throw cn(window.I18n.t('err.noFile'));''',
r'''  async function fileToCanvases(file, dpi, onProgress, pageRange) {
    if (!file) throw cn(window.I18n.t('err.noFile'));''')
add("G04b-fileToCanvases-pdf-pass",
r"        case 'pdf':  return await pdfToCanvases(file, dpi, onProgress);",
r"        case 'pdf':  return await pdfToCanvases(file, dpi, onProgress, pageRange);")

# ---------- G05 canvasesToPdf 元数据 ----------
add("G05a-canvasesToPdf-sig",
r'''  async function canvasesToPdf(canvases, onProgress) {
    if (!global.pdfLib || !global.pdfLib.PDFDocument) {''',
r'''  async function canvasesToPdf(canvases, onProgress, metadata) {
    if (!global.pdfLib || !global.pdfLib.PDFDocument) {''')
add("G05b-canvasesToPdf-metadata",
r'''    // 注意：pdf-lib 不支持权限密码，save({userPassword:...}) 会被忽略，
    // 因此这里不传任何密码参数；浏览器端仅保证「文字不可选」而非「禁改」。
    var bytes = await doc.save();''',
r'''    // v1.24.0 可选输出元数据（纯本地；输出为全新栅格化 PDF，不继承源 PDF 元数据）
    // pdf-lib 的 setKeywords 要求数组（内部 join(" ")）；各字段独立容错，避免单点失败阻断 Producer 清理
    if (metadata && typeof metadata === 'object') {
      var setMetaField = function (has, fn) {
        try { if (has) fn(); } catch (metaErr) { /* 单个元数据字段失败不阻断其余字段与 PDF 生成 */ }
      };
      setMetaField(!!metadata.title, function () { doc.setTitle(String(metadata.title).slice(0, 120)); });
      setMetaField(!!metadata.author, function () { doc.setAuthor(String(metadata.author).slice(0, 120)); });
      setMetaField(!!metadata.subject, function () { doc.setSubject(String(metadata.subject).slice(0, 120)); });
      setMetaField(!!metadata.keywords, function () {
        var kwArr = String(metadata.keywords).split(/[,，;；\s]+/).map(function (k) { return k.trim().slice(0, 60); }).filter(Boolean).slice(0, 20);
        if (kwArr.length && typeof doc.setKeywords === 'function') doc.setKeywords(kwArr);
      });
      if (metadata.clearProducer !== false && typeof doc.setProducer === 'function') {
        try { doc.setProducer(''); } catch (producerErr) { /* 忽略 Producer 清理失败 */ }
      }
    }
    // 注意：pdf-lib 不支持权限密码，save({userPassword:...}) 会被忽略，
    // 因此这里不传任何密码参数；浏览器端仅保证「文字不可选」而非「禁改」。
    var bytes = await doc.save();''')

# ---------- G06 Converter 暴露 parsePageRange ----------
add("G06-expose-parseRange",
r'''  global.Converter = {
    fileToCanvases: fileToCanvases,
    canvasesToPdf: canvasesToPdf,
    SUPPORTED: SUPPORTED,
    MAX_EDGE: MAX_EDGE,
    DEFAULT_DPI: DEFAULT_DPI
  };''',
r'''  global.Converter = {
    fileToCanvases: fileToCanvases,
    canvasesToPdf: canvasesToPdf,
    parsePageRange: parsePageRange,
    SUPPORTED: SUPPORTED,
    MAX_EDGE: MAX_EDGE,
    DEFAULT_DPI: DEFAULT_DPI
  };''')

# ---------- G07 body：P 页范围控件（DPI 后） ----------
add("G07-body-pageRange",
r'''        <small data-i18n="dpi.hint">越高越清晰，生成耗时和文件体积也越大</small>
      </label>
      <div class="field field-wide security-field">''',
r'''        <small data-i18n="dpi.hint">越高越清晰，生成耗时和文件体积也越大</small>
      </label>
      <label class="field field-wide pdf-page-range-field">
        <span data-i18n="pageRange.label">PDF 页面范围（仅 PDF 生效）</span>
        <input type="text" id="pdfPageRange" maxlength="80" autocomplete="off" data-i18n-placeholder="pageRange.placeholder" placeholder="留空=全部页；如 1-3,5">
        <small data-i18n="pageRange.hint">支持 1-3、5、7-9 等区间，逗号或空格分隔；留空处理全部页。非 PDF 文件忽略此项。</small>
        <em class="err" id="err-pdfPageRange"></em>
      </label>
      <div class="field field-wide security-field">''')

# ---------- G08 body：M 元数据折叠组（加密区后、命名网格前） ----------
add("G08-body-metadata",
r'''        </div>
      </div>
      <div class="form-grid name-grid">''',
r'''        </div>
      </div>
      <details class="metadata-details field field-wide">
        <summary data-i18n="metadata.detailsLabel">输出 PDF 元数据（可选，仅写入新生成的 PDF）</summary>
        <div class="metadata-grid">
          <label class="field"><span data-i18n="metadata.title">标题</span><input type="text" id="metaTitle" maxlength="120" autocomplete="off"></label>
          <label class="field"><span data-i18n="metadata.author">作者</span><input type="text" id="metaAuthor" maxlength="120" autocomplete="off"></label>
          <label class="field"><span data-i18n="metadata.subject">主题</span><input type="text" id="metaSubject" maxlength="120" autocomplete="off"></label>
          <label class="field"><span data-i18n="metadata.keywords">关键词（逗号分隔）</span><input type="text" id="metaKeywords" maxlength="200" autocomplete="off"></label>
          <label class="field field-wide metadata-producer-field"><span class="zip-flat-label"><input type="checkbox" id="metaClearProducer" checked> <span data-i18n="metadata.clearProducer">清空生成工具标识（Producer）</span></span><small data-i18n="metadata.clearProducerHint">默认勾选：不向 PDF 写入 pdf-lib 生成标识；自定义标题/作者等仅在填写时写入。</small></label>
        </div>
      </details>
      <div class="form-grid name-grid">''')

# ---------- G09 body：Z ZIP 排序（扁平化后） ----------
add("G09-body-zipSort",
r'''          <small data-i18n="name.zipFlatHint">开启后 ZIP 条目只保留文件名，重名自动编号；默认关闭，保留源目录结构。</small>
        </label>
        <div class="field field-wide name-preview-field">''',
r'''          <small data-i18n="name.zipFlatHint">开启后 ZIP 条目只保留文件名，重名自动编号；默认关闭，保留源目录结构。</small>
        </label>
        <label class="field zip-sort-field">
          <span data-i18n="zip.sortLabel">ZIP 条目排序</span>
          <select id="zipEntrySort" data-i18n-aria="zip.sortAria" aria-label="ZIP 条目排序">
            <option value="order" selected data-i18n="zip.sortOrder">生成顺序（默认）</option>
            <option value="nameAsc" data-i18n="zip.sortNameAsc">名称 A–Z</option>
            <option value="nameDesc" data-i18n="zip.sortNameDesc">名称 Z–A</option>
          </select>
          <small data-i18n="zip.sortHint">仅影响 ZIP 内条目排列，不改变文件内容；清单 manifest 始终置于末尾。</small>
        </label>
        <div class="field field-wide name-preview-field">''')

# ---------- G10 body：U 全局异常容器 ----------
add("G10-body-globalGuard",
r'  <p id="globalError" class="global-error" role="alert" hidden></p>',
r'''  <p id="globalError" class="global-error" role="alert" hidden></p>
  <div id="globalErrorGuard" class="global-error-guard" role="alert" hidden>
    <div class="global-error-guard-body">
      <span id="globalErrorGuardText" class="global-error-guard-text"></span>
      <span class="global-error-guard-actions">
        <button type="button" id="globalErrorGuardCopy" class="btn btn-secondary btn-small" data-i18n="globalError.copyBtn">复制诊断</button>
        <button type="button" id="globalErrorGuardClose" class="btn btn-secondary btn-small" data-i18n="globalError.closeBtn">关闭</button>
      </span>
    </div>
  </div>''')

# ---------- G11 CSS：v1.24 样式（</style> 前） ----------
add("G11-css-v124",
r'</style>',
r'''/* ===== v1.24.0 页范围 / 元数据 / ZIP排序 / 体检定位 / 全局异常兜底 ===== */
.pdf-page-range-field input, .metadata-details input, .zip-sort-field select { width:100%; }
.metadata-details { border:1px solid var(--rule); border-radius:10px; padding:10px 14px; margin:4px 0 12px; background:var(--sheet); }
.metadata-details > summary { cursor:pointer; font-weight:700; color:var(--ink); padding:2px 0; }
.metadata-grid { display:grid; grid-template-columns:1fr 1fr; gap:10px 14px; margin-top:10px; }
.metadata-grid .field-wide { grid-column:1 / -1; }
.metadata-producer-field .zip-flat-label { display:flex; align-items:center; gap:8px; font-weight:600; }
.zip-sort-field { min-width:200px; }
.queue-health-item.is-locatable { cursor:pointer; }
.queue-health-item.is-locatable:hover { background:var(--sheet); }
.queue-health-item.is-locatable:focus-visible { outline:2px solid var(--seal); outline-offset:2px; }
.queue-health-meta.is-notice { color:#1F6F3C; }
.queue-locate-flash { animation:queueLocateFlash 1.8s ease-out 1; border-radius:8px; }
@keyframes queueLocateFlash { 0%{ background:rgba(168,50,43,.22); box-shadow:0 0 0 2px rgba(168,50,43,.55);} 70%{ background:rgba(168,50,43,.10);} 100%{ background:transparent; box-shadow:none;} }
.global-error-guard { margin:10px 0; padding:10px 14px; border:1px solid rgba(212,106,94,.55); background:rgba(212,106,94,.10); border-radius:10px; color:var(--ink); }
.global-error-guard-body { display:flex; align-items:flex-start; justify-content:space-between; gap:12px; flex-wrap:wrap; }
.global-error-guard-text { flex:1 1 320px; font-size:13px; line-height:1.6; }
.global-error-guard-actions { display:inline-flex; gap:8px; flex:0 0 auto; }
@media (max-width:640px){ .metadata-grid { grid-template-columns:1fr; } }
</style>''')

# ---------- G12 el 缓存 + errEls ----------
add("G12a-el-cache",
r"    globalError: document.getElementById('globalError'),",
r'''    globalError: document.getElementById('globalError'),
    globalErrorGuard: document.getElementById('globalErrorGuard'),
    globalErrorGuardText: document.getElementById('globalErrorGuardText'),
    globalErrorGuardCopy: document.getElementById('globalErrorGuardCopy'),
    globalErrorGuardClose: document.getElementById('globalErrorGuardClose'),
    pdfPageRange: document.getElementById('pdfPageRange'),
    metaTitle: document.getElementById('metaTitle'),
    metaAuthor: document.getElementById('metaAuthor'),
    metaSubject: document.getElementById('metaSubject'),
    metaKeywords: document.getElementById('metaKeywords'),
    metaClearProducer: document.getElementById('metaClearProducer'),
    zipEntrySort: document.getElementById('zipEntrySort'),''')
add("G12b-errEls",
r'''    pdfOwnerPasswordConfirm: document.getElementById('err-pdfOwnerPasswordConfirm')
  };''',
r'''    pdfOwnerPasswordConfirm: document.getElementById('err-pdfOwnerPasswordConfirm'),
    pdfPageRange: document.getElementById('err-pdfPageRange')
  };''')

# ---------- G13a P/Z/M 偏好与 collect/restore（isZipFlatEnabled 前） ----------
add("G13a-pzm-prefs",
r'''  function isZipFlatEnabled() {
    return !!(el.zipFlatDir && el.zipFlatDir.checked);
  }''',
r'''  // ===== v1.24.0 页范围 / ZIP排序 / 输出元数据 偏好（纯本地，try/catch） =====
  var ZIP_ENTRY_SORT_STORAGE_KEY = 'wb-image-pdf-zip-sort-v1';
  var PAGE_RANGE_STORAGE_KEY = 'wb-image-pdf-page-range-v1';
  var PDF_METADATA_STORAGE_KEY = 'wb-image-pdf-metadata-v1';
  function loadZipEntrySortPreference() {
    try { var v = window.localStorage.getItem(ZIP_ENTRY_SORT_STORAGE_KEY); return (v === 'nameAsc' || v === 'nameDesc') ? v : 'order'; } catch (e) { return 'order'; }
  }
  function saveZipEntrySortPreference(v) {
    try { window.localStorage.setItem(ZIP_ENTRY_SORT_STORAGE_KEY, (v === 'nameAsc' || v === 'nameDesc') ? v : 'order'); } catch (e) {}
  }
  function loadPageRangePreference() {
    try { return String(window.localStorage.getItem(PAGE_RANGE_STORAGE_KEY) || '').slice(0, 80); } catch (e) { return ''; }
  }
  function savePageRangePreference(v) {
    try { window.localStorage.setItem(PAGE_RANGE_STORAGE_KEY, String(v || '').slice(0, 80)); } catch (e) {}
  }
  function collectMetadataSettings() {
    return {
      title: el.metaTitle ? el.metaTitle.value.trim().slice(0, 120) : '',
      author: el.metaAuthor ? el.metaAuthor.value.trim().slice(0, 120) : '',
      subject: el.metaSubject ? el.metaSubject.value.trim().slice(0, 120) : '',
      keywords: el.metaKeywords ? el.metaKeywords.value.trim().slice(0, 200) : '',
      clearProducer: el.metaClearProducer ? !!el.metaClearProducer.checked : true
    };
  }
  function loadMetadataPreference() {
    try {
      var raw = window.localStorage.getItem(PDF_METADATA_STORAGE_KEY);
      if (!raw) return null;
      var obj = JSON.parse(raw);
      return (obj && typeof obj === 'object') ? obj : null;
    } catch (e) { return null; }
  }
  function saveMetadataPreference(settings) {
    try { window.localStorage.setItem(PDF_METADATA_STORAGE_KEY, JSON.stringify(settings || collectMetadataSettings())); } catch (e) {}
  }
  function restoreMetadataSettings() {
    var s = loadMetadataPreference();
    if (!s) return;
    if (el.metaTitle) el.metaTitle.value = String(s.title || '').slice(0, 120);
    if (el.metaAuthor) el.metaAuthor.value = String(s.author || '').slice(0, 120);
    if (el.metaSubject) el.metaSubject.value = String(s.subject || '').slice(0, 120);
    if (el.metaKeywords) el.metaKeywords.value = String(s.keywords || '').slice(0, 200);
    if (el.metaClearProducer) el.metaClearProducer.checked = (s.clearProducer !== false);
  }

  function isZipFlatEnabled() {
    return !!(el.zipFlatDir && el.zipFlatDir.checked);
  }''')

# ---------- G13b U 全局异常兜底（copyErrorDiagnostic 后） ----------
add("G13b-global-guard",
r'''  async function copyErrorDiagnostic(btn) {
    var ok = await copyTextToClipboard(buildErrorDiagnostic(btn));
    setStatus(ok ? 'status.errorCopied' : 'status.errorCopyFailed', null, ok ? 'success' : 'error');
  }''',
r'''  async function copyErrorDiagnostic(btn) {
    var ok = await copyTextToClipboard(buildErrorDiagnostic(btn));
    setStatus(ok ? 'status.errorCopied' : 'status.errorCopyFailed', null, ok ? 'success' : 'error');
  }

  // ===== v1.24.0 全局未捕获异常兜底（脱敏诊断，不阻断主流程） =====
  var globalGuardLastError = null;
  var globalGuardLastKey = '';
  var globalGuardLastAt = 0;
  var globalGuardCount = 0;
  function buildGlobalDiagnostic(err) {
    var e = (err && typeof err === 'object') ? err : (globalGuardLastError || {});
    var version = el.appVersion ? el.appVersion.textContent.trim() : 'v1.24.0';
    var name = e.name || 'Error';
    var message = e.message || String(err || 'unknown');
    var stack = e.stack ? String(e.stack).slice(0, 1200) : '';
    var ua = (navigator.userAgent || '').slice(0, 200);
    return [
      '图片型PDF水印工具 ' + version + ' 全局异常诊断',
      '时间: ' + new Date().toISOString(),
      '类型: ' + name,
      '信息: ' + message,
      'UA: ' + ua,
      '堆栈: ' + stack,
      '说明: 本诊断仅含错误信息与运行环境，不含文件名、文件内容、密码或令牌。'
    ].join('\n');
  }
  function showGlobalErrorGuard(err) {
    if (!el.globalErrorGuard || !el.globalErrorGuardText) return;
    var errObj = (err && typeof err === 'object') ? err : new Error(String(err || 'unknown'));
    globalGuardLastError = errObj;
    var now = Date.now();
    var key = errObj.message ? String(errObj.message) : 'unknown';
    if (key === globalGuardLastKey && now - globalGuardLastAt < 3000) { globalGuardCount++; }
    else { globalGuardLastKey = key; globalGuardLastAt = now; globalGuardCount = 1; }
    var base = tr('globalError.guardText');
    el.globalErrorGuardText.textContent = globalGuardCount > 1 ? base + '（重复 ' + globalGuardCount + ' 次）' : base;
    el.globalErrorGuard.hidden = false;
  }
  function initGlobalErrorGuard() {
    if (window.__v124GuardInstalled) return;
    window.__v124GuardInstalled = true;
    window.addEventListener('error', function (event) {
      if (!event) return;
      if (!event.message && event.target && event.target !== window) return; // 资源加载错误
      showGlobalErrorGuard(event.error || event.message || new Error('error'));
    });
    window.addEventListener('unhandledrejection', function (event) {
      var reason = event && event.reason;
      showGlobalErrorGuard(reason && (reason.stack || reason.message) ? reason : new Error(String(reason || 'unhandled rejection')));
    });
  }''')

# ---------- G13c I 定位函数（inspectQueue 前） ----------
add("G13c-locate-queue-file",
r'''  async function inspectQueue() {''',
r'''  function locateQueueFile(fileId) {
    if (fileId === null || fileId === undefined) return;
    var node = el.fileList ? el.fileList.querySelector('.file-item[data-id="' + String(fileId) + '"]') : null;
    if (!node) {
      setStatus('queue.locateNotFound', null, 'warn');
      return;
    }
    try { node.scrollIntoView({ behavior: 'smooth', block: 'center' }); } catch (e) { try { node.scrollIntoView(); } catch (e2) {} }
    node.classList.remove('queue-locate-flash');
    void node.offsetWidth; // 重置高亮动画
    node.classList.add('queue-locate-flash');
    try { node.focus({ preventScroll: true }); } catch (e) { try { node.focus(); } catch (e2) {} }
    setTimeout(function () { node.classList.remove('queue-locate-flash'); }, 1900);
  }

  async function inspectQueue() {''')

# ---------- G14a I 重复组定位按钮 ----------
add("G14a-dup-locate-btn",
r'''        dedupeBtn.addEventListener('click', dedupeDuplicateSelection);
        duplicateLi.appendChild(dedupeBtn);
      }
      el.queueHealthList.appendChild(duplicateLi);''',
r'''        dedupeBtn.addEventListener('click', dedupeDuplicateSelection);
        duplicateLi.appendChild(dedupeBtn);
        var locateDupBtn = document.createElement('button');
        locateDupBtn.type = 'button';
        locateDupBtn.id = 'queueLocateDupBtn';
        locateDupBtn.className = 'btn btn-secondary btn-small queue-locate-btn';
        locateDupBtn.textContent = tr('queue.locateDupBtn');
        locateDupBtn.title = tr('queue.locateDupTitle');
        locateDupBtn.setAttribute('aria-label', tr('queue.locateDupBtn'));
        locateDupBtn.addEventListener('click', function () {
          var firstDup = (h.items || []).filter(function (r) { return r.notice; })[0];
          if (firstDup && firstDup.fileId) locateQueueFile(firstDup.fileId);
        });
        duplicateLi.appendChild(locateDupBtn);
      }
      el.queueHealthList.appendChild(duplicateLi);''')

# ---------- G14b I 文件体检行可点击 + warning/notice 分离 ----------
add("G14b-queue-row-render",
r'''    h.items.forEach(function (row) {
      var li = document.createElement('li');
      li.className = 'queue-health-item' + (row.warning ? ' is-warning' : '');
      var name = document.createElement('span');
      name.className = 'queue-health-name';
      name.textContent = row.name;
      var meta = document.createElement('span');
      meta.className = 'queue-health-meta';
      meta.textContent = row.warning ? tr('queue.warning', { msg: row.warning }) : row.meta;
      li.appendChild(name);
      li.appendChild(meta);
      el.queueHealthList.appendChild(li);
    });''',
r'''    h.items.forEach(function (row) {
      var li = document.createElement('li');
      var locatable = !state.running && row.fileId;
      li.className = 'queue-health-item' + (row.warning ? ' is-warning' : '') + (locatable ? ' is-locatable' : '');
      if (locatable) {
        li.setAttribute('data-file-id', String(row.fileId));
        li.setAttribute('role', 'button');
        li.setAttribute('tabindex', '0');
        li.setAttribute('aria-label', tr('queue.locateAria', { name: row.name }));
        li.title = tr('queue.locateTitle');
        li.addEventListener('click', function () { locateQueueFile(row.fileId); });
        li.addEventListener('keydown', function (e) {
          if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); locateQueueFile(row.fileId); }
        });
      }
      var name = document.createElement('span');
      name.className = 'queue-health-name';
      name.textContent = row.name;
      var meta = document.createElement('span');
      meta.className = 'queue-health-meta';
      var parts = [];
      if (row.warning) parts.push(tr('queue.warning', { msg: row.warning }));
      if (row.notice) parts.push(row.notice);
      if (!parts.length) parts.push(row.meta || '');
      meta.textContent = parts.join('；');
      if (row.notice && !row.warning) meta.classList.add('is-notice');
      li.appendChild(name);
      li.appendChild(meta);
      el.queueHealthList.appendChild(li);
    });''')

# ---------- G15a inspectQueue row 增加 fileId ----------
add("G15a-row-fileId",
r"        var row = { name: item.name, meta: '', warning: '' };",
r"        var row = { name: item.name, meta: '', warning: '', notice: '', fileId: item.id };")

# ---------- G15b 重复提示写入 notice 而非 warning ----------
add("G15b-dup-to-notice",
r'''          items.forEach(function (row) {
            if (row.fingerprint === hash) {
              var duplicateText = tr('queue.contentDuplicate', { names: names.join('、') });
              row.warning = row.warning ? row.warning + '；' + duplicateText : duplicateText;
            }
          });''',
r'''          items.forEach(function (row) {
            if (row.fingerprint === hash) {
              var duplicateText = tr('queue.contentDuplicate', { names: names.join('、') });
              row.notice = row.notice ? row.notice + '；' + duplicateText : duplicateText;
            }
          });''')

# ---------- G16 readOpts 增加 pageRange/metadata ----------
add("G16-readOpts",
r'''      dpi: parseInt(el.dpi.value, 10) || 200,
      security: collectSecuritySettings()
    };''',
r'''      dpi: parseInt(el.dpi.value, 10) || 200,
      pageRange: el.pdfPageRange ? el.pdfPageRange.value.trim() : '',
      metadata: collectMetadataSettings(),
      security: collectSecuritySettings()
    };''')

# ---------- G17a validate 页范围格式 ----------
add("G17a-validate-range",
r'''    var securityErrors = validateSecuritySettings();
    Object.keys(securityErrors).forEach(function (key) { errors[key] = securityErrors[key]; });''',
r'''    var securityErrors = validateSecuritySettings();
    Object.keys(securityErrors).forEach(function (key) { errors[key] = securityErrors[key]; });

    if (el.pdfPageRange && el.pdfPageRange.value.trim()) {
      try { window.Converter.parsePageRange(el.pdfPageRange.value, null); }
      catch (rangeErr) { errors.pdfPageRange = tr('err.pageRangeInvalid'); }
    }''')

# ---------- G17b ERR_FIELD_MAP 接入 ----------
add("G17b-err-field-map",
r'''      pdfOwnerPasswordConfirm: 'pdfOwnerPasswordConfirm'
    };''',
r'''      pdfOwnerPasswordConfirm: 'pdfOwnerPasswordConfirm',
      pdfPageRange: 'pdfPageRange'
    };''')

# ---------- G18 processFileItem 透传 ----------
add("G18a-process-fileToCanvases",
r"      var canvases = await window.Converter.fileToCanvases(item.file, opts.dpi);",
r"      var canvases = await window.Converter.fileToCanvases(item.file, opts.dpi, null, opts.pageRange);")
add("G18b-process-canvasesToPdf",
r"      var output = await window.Converter.canvasesToPdf(canvases);",
r"      var output = await window.Converter.canvasesToPdf(canvases, null, opts.metadata);")

# ---------- G19 预览显式不传页范围 ----------
add("G19-preview-null-range",
r"      var canvases = await window.Converter.fileToCanvases(first.file, opts.dpi);",
r"      var canvases = await window.Converter.fileToCanvases(first.file, opts.dpi, null, null);")

# ---------- G20a manifest 记录 zipEntrySort ----------
add("G20a-manifest-sort",
r'''        zipName: options.zipName || (state.zip && state.zip.name) || '',
        flat: flat,
        entryCount: sourceItems.length,''',
r'''        zipName: options.zipName || (state.zip && state.zip.name) || '',
        flat: flat,
        zipEntrySort: (el.zipEntrySort && el.zipEntrySort.value) || 'order',
        entryCount: sourceItems.length,''')

# ---------- G20b ZIP 条目排序（manifest 固定末尾） ----------
add("G20b-zip-sort-return",
r"    return Object.keys(entryMap).map(function (name) { return entryMap[name]; });",
r'''    var sortMode = (el.zipEntrySort && el.zipEntrySort.value) || 'order';
    var allNames = Object.keys(entryMap);
    var manifestNames = allNames.filter(function (n) { return /^manifest(-\d+)?\.json$/.test(n); });
    var dataNames = allNames.filter(function (n) { return !/^manifest(-\d+)?\.json$/.test(n); });
    if (sortMode === 'nameAsc' || sortMode === 'nameDesc') {
      dataNames.sort(function (a, b) {
        var cmp = a.localeCompare(b, 'zh-Hans-CN', { numeric: true, sensitivity: 'base' });
        return sortMode === 'nameDesc' ? -cmp : cmp;
      });
    }
    var orderedNames = dataNames.concat(manifestNames);
    return orderedNames.map(function (name) { return entryMap[name]; });''')

# ---------- G21 事件绑定：Z/P/M/U ----------
add("G21-bind-events",
r'''    if (el.zipFlatDir) {
      el.zipFlatDir.addEventListener('change', function () {
        persistNameSettings();
        updateNamePreview();
      });
    }''',
r'''    if (el.zipFlatDir) {
      el.zipFlatDir.addEventListener('change', function () {
        persistNameSettings();
        updateNamePreview();
      });
    }
    if (el.zipEntrySort) {
      el.zipEntrySort.addEventListener('change', function () {
        saveZipEntrySortPreference(el.zipEntrySort.value);
        // 全部 ZIP 按钮使用生成完成时预构建的 blob；排序切换后按新顺序重建
        if (state.results && state.results.some(function (r) { return r.ok; })) buildZipLink();
      });
    }
    if (el.pdfPageRange) {
      el.pdfPageRange.addEventListener('input', function () { savePageRangePreference(el.pdfPageRange.value); validate(); updateRunState(); });
      el.pdfPageRange.addEventListener('change', function () { savePageRangePreference(el.pdfPageRange.value); validate(); updateRunState(); });
    }
    ['metaTitle', 'metaAuthor', 'metaSubject', 'metaKeywords'].forEach(function (key) {
      var node = el[key];
      if (node) node.addEventListener('input', function () { saveMetadataPreference(collectMetadataSettings()); });
    });
    if (el.metaClearProducer) {
      el.metaClearProducer.addEventListener('change', function () { saveMetadataPreference(collectMetadataSettings()); });
    }
    if (el.globalErrorGuardCopy) {
      el.globalErrorGuardCopy.addEventListener('click', async function () {
        var ok = await copyTextToClipboard(buildGlobalDiagnostic());
        el.globalErrorGuardCopy.textContent = ok ? tr('globalError.copied') : tr('globalError.copyFailed');
        setTimeout(function () { el.globalErrorGuardCopy.textContent = tr('globalError.copyBtn'); }, 1800);
      });
    }
    if (el.globalErrorGuardClose) {
      el.globalErrorGuardClose.addEventListener('click', function () {
        if (el.globalErrorGuard) el.globalErrorGuard.hidden = true;
      });
    }''')

# ---------- G22 启动恢复 + 全局守卫 ----------
add("G22-boot-restore",
r'''  state.resultSort = loadResultSortPreference();
  if (el.resultSort) el.resultSort.value = state.resultSort;
  state.history = loadRunHistory();''',
r'''  state.resultSort = loadResultSortPreference();
  if (el.resultSort) el.resultSort.value = state.resultSort;
  if (el.zipEntrySort) el.zipEntrySort.value = loadZipEntrySortPreference();
  if (el.pdfPageRange) el.pdfPageRange.value = loadPageRangePreference();
  restoreMetadataSettings();
  initGlobalErrorGuard();
  state.history = loadRunHistory();''')

# ---------- G23 zh i18n ----------
add("G23-i18n-zh",
r"      'queue.warning': '解析失败：{msg}',",
r'''      'queue.warning': '解析失败：{msg}',
      'pageRange.label': 'PDF 页面范围（仅 PDF 生效）',
      'pageRange.placeholder': '留空=全部页；如 1-3,5',
      'pageRange.hint': '支持 1-3、5、7-9 等区间，逗号或空格分隔；留空处理全部页。非 PDF 文件忽略此项。',
      'err.pageRangeInvalid': '页面范围格式不正确，示例：1-3,5（仅支持数字、逗号、空格与连字符，区间起始不大于结束）',
      'err.pageRangeOutOfRange': '页面范围超出 PDF 总页数（共 {total} 页）',
      'metadata.detailsLabel': '输出 PDF 元数据（可选，仅写入新生成的 PDF）',
      'metadata.title': '标题',
      'metadata.author': '作者',
      'metadata.subject': '主题',
      'metadata.keywords': '关键词（逗号分隔）',
      'metadata.clearProducer': '清空生成工具标识（Producer）',
      'metadata.clearProducerHint': '默认勾选：不向 PDF 写入 pdf-lib 生成标识；自定义标题/作者等仅在填写时写入。',
      'zip.sortLabel': 'ZIP 条目排序',
      'zip.sortAria': 'ZIP 条目排序方式',
      'zip.sortOrder': '生成顺序（默认）',
      'zip.sortNameAsc': '名称 A–Z',
      'zip.sortNameDesc': '名称 Z–A',
      'zip.sortHint': '仅影响 ZIP 内条目排列，不改变文件内容；清单 manifest 始终置于末尾。',
      'queue.locateAria': '在文件列表中定位「{name}」',
      'queue.locateTitle': '点击在文件列表中定位该文件',
      'queue.locateDupBtn': '定位首个重复文件',
      'queue.locateDupTitle': '在文件列表中高亮定位首个内容重复的文件',
      'queue.locateNotFound': '未在当前文件列表中找到该文件（可能被搜索或筛选隐藏），请先清除搜索/筛选后重试。',
      'globalError.guardText': '程序遇到一个未预期的问题，已自动拦截，未影响已生成的文件。可复制诊断信息反馈，或关闭本提示继续操作。',
      'globalError.copyBtn': '复制诊断',
      'globalError.closeBtn': '关闭',
      'globalError.copied': '已复制',
      'globalError.copyFailed': '复制失败，请手动选择',
''')

# ---------- G24 en i18n ----------
add("G24-i18n-en",
r"      'queue.warning': 'Inspection failed: {msg}',",
r'''      'queue.warning': 'Inspection failed: {msg}',
      'pageRange.label': 'PDF page range (PDF only)',
      'pageRange.placeholder': 'Blank = all pages; e.g. 1-3,5',
      'pageRange.hint': 'Supports ranges like 1-3, 5, 7-9 separated by commas or spaces. Blank processes all pages. Ignored for non-PDF files.',
      'err.pageRangeInvalid': 'Invalid page range. Example: 1-3,5 (digits, commas, spaces and hyphens only; start must be <= end).',
      'err.pageRangeOutOfRange': 'Page range exceeds the PDF page count ({total} pages).',
      'metadata.detailsLabel': 'Output PDF metadata (optional; written only to newly generated PDFs)',
      'metadata.title': 'Title',
      'metadata.author': 'Author',
      'metadata.subject': 'Subject',
      'metadata.keywords': 'Keywords (comma separated)',
      'metadata.clearProducer': 'Clear generator identifier (Producer)',
      'metadata.clearProducerHint': 'Checked by default: do not write the pdf-lib producer identifier; custom title/author are written only when filled.',
      'zip.sortLabel': 'ZIP entry order',
      'zip.sortAria': 'ZIP entry sorting',
      'zip.sortOrder': 'Generation order (default)',
      'zip.sortNameAsc': 'Name A–Z',
      'zip.sortNameDesc': 'Name Z–A',
      'zip.sortHint': 'Only changes entry order inside the ZIP, not file contents; the manifest is always placed last.',
      'queue.locateAria': 'Locate "{name}" in the file list',
      'queue.locateTitle': 'Click to locate this file in the list',
      'queue.locateDupBtn': 'Locate first duplicate',
      'queue.locateDupTitle': 'Highlight and locate the first content-duplicate file in the list',
      'queue.locateNotFound': 'This file is not in the current list (it may be hidden by search/filter). Clear search/filter and try again.',
      'globalError.guardText': 'An unexpected issue was caught automatically; generated files are unaffected. Copy diagnostics to report it, or close this notice to continue.',
      'globalError.copyBtn': 'Copy diagnostics',
      'globalError.closeBtn': 'Close',
      'globalError.copied': 'Copied',
      'globalError.copyFailed': 'Copy failed; please select manually',
''')

# ---------- G25 运行中禁用新控件 ----------
add("G25-disable-on-run",
r"    if (el.resultSort) el.resultSort.disabled = state.running;",
r'''    if (el.resultSort) el.resultSort.disabled = state.running;
    if (el.zipEntrySort) el.zipEntrySort.disabled = state.running;
    if (el.pdfPageRange) el.pdfPageRange.disabled = state.running;
    ['metaTitle', 'metaAuthor', 'metaSubject', 'metaKeywords', 'metaClearProducer'].forEach(function (key) {
      if (el[key]) el[key].disabled = state.running;
    });''')

def main():
    if not os.path.exists(TARGET):
        print("FATAL: target missing:", TARGET); sys.exit(2)
    with open(TARGET, "r", encoding="utf-8") as f:
        html = f.read()
    original_len = len(html)
    failures = []
    for name, old, new, expected in PATCHES:
        cnt = html.count(old)
        if cnt != expected:
            failures.append((name, expected, cnt))
            print("MISS  %-28s expected=%d actual=%d" % (name, expected, cnt))
        else:
            print("OK    %-28s x%d" % (name, cnt))
    if failures:
        print("\n%d patch(es) failed; NO write-back. Aborting." % len(failures))
        sys.exit(1)
    shutil.copy2(TARGET, BACKUP)
    for name, old, new, expected in PATCHES:
        html = html.replace(old, new, 1)
    with open(TARGET, "w", encoding="utf-8") as f:
        f.write(html)
    print("\nAll %d patches applied." % len(PATCHES))
    print("bytes: %d -> %d" % (original_len, len(html)))
    print("v1.24.0 occurrences:", html.count("v1.24.0"))
    print("v1.23.0 remaining:", html.count("v1.23.0"), "(expected 1: CSS history comment)")
    print("backup:", BACKUP)

if __name__ == "__main__":
    main()
