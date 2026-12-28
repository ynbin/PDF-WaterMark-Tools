# -*- coding: utf-8 -*-
"""v1.26.0 事务补丁 Part2：C 手动重试 / S WakeLock / B 历史导入导出 /
E 环境自检 / W 详情导航 的 JS 逻辑、绑定、键盘与启动接入。"""
import sys, os, hashlib

PATH = "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
with open(PATH, "r", encoding="utf-8") as f:
    s = f.read()
orig_len = len(s.encode("utf-8"))

def rep(name, old, new, expected=1):
    global s
    c = s.count(old)
    if c != expected:
        print("FAIL [%s] expected=%d actual=%d" % (name, expected, c))
        sys.exit(1)
    s = s.replace(old, new, 1)
    print("OK   [%s] x%d" % (name, c))

# B1 C 手动重试接入自动重试（开关关时 WithAutoRetry 内 maxAttempts=1，等价单次）
rep("B1-retry-failed",
    "      var result = await processFileItem(item, k, batchStamp, opts, usedOut, desiredName, conflictStrategy);",
    "      var result = await processFileItemWithAutoRetry(item, k, batchStamp, opts, usedOut, desiredName, conflictStrategy);", 1)

# B2 S updateRunState 末尾同步屏幕常亮（生成开始/结束/取消/失败均经过此处）
rep("B2-update-run-state",
    "    updateBeforeUnloadGuard();\n    updateWmPresetActions();\n  }",
    "    syncScreenWakeLock();\n    updateBeforeUnloadGuard();\n    updateWmPresetActions();\n  }", 1)

# B3 W openResultDetail 末尾刷新前后导航
rep("B3-open-detail-nav",
    "    el.resultDetailModal.hidden = false;\n    document.body.style.overflow = 'hidden';\n    if (el.resultDetailClose) el.resultDetailClose.focus();\n  }",
    "    el.resultDetailModal.hidden = false;\n    document.body.style.overflow = 'hidden';\n    if (el.resultDetailClose) el.resultDetailClose.focus();\n    updateDetailNav();\n  }", 1)

# B4 bindEvents：B/E/W 绑定 + E 焦点陷阱
rep("B4-bind-events",
    "    if (el.historyBtn) el.historyBtn.addEventListener('click', toggleHistoryPanel);\n"
    "    if (el.clearHistoryBtn) el.clearHistoryBtn.addEventListener('click', clearRunHistory);",
    "    if (el.historyBtn) el.historyBtn.addEventListener('click', toggleHistoryPanel);\n"
    "    if (el.clearHistoryBtn) el.clearHistoryBtn.addEventListener('click', clearRunHistory);\n"
    "    if (el.exportHistoryBtn) el.exportHistoryBtn.addEventListener('click', exportRunHistory);\n"
    "    if (el.importHistoryBtn) el.importHistoryBtn.addEventListener('click', function () { if (el.historyInput) el.historyInput.click(); });\n"
    "    if (el.historyInput) el.historyInput.addEventListener('change', function () {\n"
    "      var file = el.historyInput.files && el.historyInput.files[0];\n"
    "      if (file) importHistoryFile(file);\n"
    "      el.historyInput.value = '';\n"
    "    });\n"
    "    if (el.envCheckBtn) el.envCheckBtn.addEventListener('click', openEnvCheck);\n"
    "    if (el.envCheckClose) el.envCheckClose.addEventListener('click', closeEnvCheck);\n"
    "    if (el.envCheckModal) el.envCheckModal.addEventListener('click', function (event) { if (event.target === el.envCheckModal) closeEnvCheck(); });\n"
    "    initModalFocusTrap(el.envCheckModal);\n"
    "    if (el.detailPrevBtn) el.detailPrevBtn.addEventListener('click', function () { navigateDetail(-1); });\n"
    "    if (el.detailNextBtn) el.detailNextBtn.addEventListener('click', function () { navigateDetail(1); });", 1)

# B5 W 键盘左右切换（详情弹窗可见且非输入态，置于 Escape 分支前）
rep("B5-keydown-detail-arrows",
    "      if (e.key === 'Escape') {",
    "      if (el.resultDetailModal && !el.resultDetailModal.hidden && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) {\n"
    "        var __dTag = (e.target && e.target.tagName) ? e.target.tagName : '';\n"
    "        var __dTyping = __dTag === 'INPUT' || __dTag === 'TEXTAREA' || __dTag === 'SELECT' || (e.target && e.target.isContentEditable);\n"
    "        if (!__dTyping) {\n"
    "          e.preventDefault();\n"
    "          navigateDetail(e.key === 'ArrowLeft' ? -1 : 1);\n"
    "          return;\n"
    "        }\n"
    "      }\n"
    "      if (e.key === 'Escape') {", 1)

# B6 E Esc 关闭自检弹窗（接在详情 Esc 分支之后）
rep("B6-esc-env-check",
    "        if (el.resultDetailModal && !el.resultDetailModal.hidden) {\n"
    "          closeResultDetail();\n"
    "          return;\n"
    "        }",
    "        if (el.resultDetailModal && !el.resultDetailModal.hidden) {\n"
    "          closeResultDetail();\n"
    "          return;\n"
    "        }\n"
    "        if (el.envCheckModal && !el.envCheckModal.hidden) {\n"
    "          closeEnvCheck();\n"
    "          return;\n"
    "        }", 1)

# B7 新增函数集中块（启动赋值前插入；函数声明 hoist，事件驱动调用）
FUNC_BLOCK = r'''  // ==================================================================
  // v1.26.0 新增：运行历史导出/导入（B）、浏览器环境自检（E）、
  // 生成期屏幕常亮（S）、结果详情前后导航（W）
  // ==================================================================

  // ---------- B 运行历史导出 / 导入（仅摘要，不含密码/文件内容） ----------
  function historyStamp() {
    var d = new Date();
    function p(n) { return String(n).padStart(2, '0'); }
    return d.getFullYear() + p(d.getMonth() + 1) + p(d.getDate()) + '-' + p(d.getHours()) + p(d.getMinutes()) + p(d.getSeconds());
  }

  function exportRunHistory() {
    try {
      var payload = {
        app: 'image-pdf-watermark-tool',
        kind: 'run-history',
        schema: 1,
        exportedAt: new Date().toISOString(),
        history: Array.isArray(state.history) ? state.history : []
      };
      var json = JSON.stringify(payload, null, 2);
      var ok = downloadTextFile('run-history_' + historyStamp() + '.json', json, 'application/json;charset=utf-8');
      if (ok) setStatus(tr('history.exported'));
      else setStatus(tr('history.importError'));
    } catch (err) {
      setStatus(tr('history.importError'));
    }
  }

  function normalizeHistoryRecord(raw) {
    if (!raw || typeof raw !== 'object') return null;
    function num(v) { var n = Number(v); return isFinite(n) ? n : 0; }
    return {
      id: (typeof raw.id === 'string' && raw.id) ? raw.id : ('h' + Date.now() + '-' + Math.random().toString(36).slice(2, 8)),
      startedAt: (typeof raw.startedAt === 'string' && raw.startedAt) ? raw.startedAt : ((typeof raw.finishedAt === 'string' && raw.finishedAt) ? raw.finishedAt : new Date().toISOString()),
      finishedAt: (typeof raw.finishedAt === 'string' && raw.finishedAt) ? raw.finishedAt : ((typeof raw.startedAt === 'string' && raw.startedAt) ? raw.startedAt : new Date().toISOString()),
      version: typeof raw.version === 'string' ? raw.version : '',
      trigger: typeof raw.trigger === 'string' ? raw.trigger : '',
      ok: num(raw.ok), total: num(raw.total), failed: num(raw.failed), skipped: num(raw.skipped),
      cancelled: num(raw.cancelled), bytes: num(raw.bytes), durationMs: num(raw.durationMs),
      zipName: typeof raw.zipName === 'string' ? raw.zipName : ''
    };
  }

  function importHistoryFile(file) {
    if (!file) return;
    var reader = new FileReader();
    reader.onload = function () {
      var data;
      try { data = JSON.parse(String(reader.result || '')); }
      catch (e) { setStatus(tr('history.importError')); return; }
      var incoming = Array.isArray(data) ? data : (data && Array.isArray(data.history) ? data.history : null);
      if (!incoming) { setStatus(tr('history.importError')); return; }
      var valid = [];
      for (var i = 0; i < incoming.length; i++) {
        var rec = normalizeHistoryRecord(incoming[i]);
        if (rec) valid.push(rec);
      }
      if (!valid.length) { setStatus(tr('history.importEmpty')); return; }
      var merged = [];
      var seen = {};
      var existing = Array.isArray(state.history) ? state.history : [];
      for (var j = 0; j < existing.length; j++) {
        var ex = existing[j];
        if (ex && ex.id && !seen[ex.id]) { seen[ex.id] = true; merged.push(ex); }
      }
      for (var k = 0; k < valid.length; k++) {
        var v = valid[k];
        if (v.id && seen[v.id]) {
          for (var m = 0; m < merged.length; m++) { if (merged[m].id === v.id) { merged[m] = v; break; } }
        } else {
          if (v.id) seen[v.id] = true;
          merged.push(v);
        }
      }
      merged.sort(function (a, b) {
        return String(b.finishedAt || b.startedAt || '').localeCompare(String(a.finishedAt || a.startedAt || ''));
      });
      merged = merged.slice(0, 20);
      state.history = merged;
      persistRunHistory();
      renderRunHistory();
      setStatus(tr('history.imported', { n: valid.length }));
    };
    reader.onerror = function () { setStatus(tr('history.importError')); };
    reader.readAsText(file);
  }

  // ---------- S 生成期间屏幕常亮（特性检测 + 静默降级 + 结束释放） ----------
  var wakeLockSentinel = null;
  function acquireScreenWakeLock() {
    try {
      if (!navigator.wakeLock || wakeLockSentinel) return;
      var p = navigator.wakeLock.request('screen');
      if (p && typeof p.then === 'function') {
        p.then(function (sentinel) {
          wakeLockSentinel = sentinel;
          if (sentinel && typeof sentinel.addEventListener === 'function') {
            sentinel.addEventListener('release', function () { wakeLockSentinel = null; });
          }
        }).catch(function () { wakeLockSentinel = null; });
      }
    } catch (e) { wakeLockSentinel = null; }
  }
  function releaseScreenWakeLock() {
    try {
      if (wakeLockSentinel) {
        var s = wakeLockSentinel;
        wakeLockSentinel = null;
        if (typeof s.release === 'function') {
          var rp = s.release();
          if (rp && typeof rp.catch === 'function') rp.catch(function () {});
        }
      }
    } catch (e) { wakeLockSentinel = null; }
  }
  function syncScreenWakeLock() {
    if (state.running) acquireScreenWakeLock();
    else releaseScreenWakeLock();
  }
  document.addEventListener('visibilitychange', function () {
    if (!document.hidden && state.running && !wakeLockSentinel) acquireScreenWakeLock();
  });

  // ---------- E 浏览器运行环境自检（纯只读，不上传） ----------
  function collectEnvChecks() {
    var checks = [];
    var secure = (typeof window.isSecureContext === 'boolean') ? window.isSecureContext : (location.protocol === 'https:' || location.protocol === 'file:');
    checks.push({ key: 'secureContext', label: tr('env.label.secureContext'), status: secure ? 'ok' : 'warn', advice: secure ? tr('env.advice.secureContext') : tr('env.advice.insecureContext') });
    var cryptoOk = !!(window.crypto && window.crypto.subtle && typeof window.crypto.subtle.encrypt === 'function');
    checks.push({ key: 'webcrypto', label: tr('env.label.webcrypto'), status: cryptoOk ? 'ok' : 'warn', advice: cryptoOk ? tr('env.advice.webcryptoOk') : tr('env.advice.webcryptoBad') });
    var storageOk = false;
    try {
      var probe = 'wb-env-probe-' + Date.now();
      localStorage.setItem(probe, '1');
      storageOk = localStorage.getItem(probe) === '1';
      localStorage.removeItem(probe);
    } catch (e) { storageOk = false; }
    checks.push({ key: 'storage', label: tr('env.label.storage'), status: storageOk ? 'ok' : 'warn', advice: storageOk ? tr('env.advice.storageOk') : tr('env.advice.storageBad') });
    var clipOk = !!(navigator.clipboard && typeof navigator.clipboard.writeText === 'function');
    checks.push({ key: 'clipboard', label: tr('env.label.clipboard'), status: clipOk ? 'ok' : 'warn', advice: clipOk ? tr('env.advice.clipboardOk') : tr('env.advice.clipboardWarn') });
    var wlOk = !!(navigator.wakeLock && typeof navigator.wakeLock.request === 'function');
    checks.push({ key: 'wakelock', label: tr('env.label.wakelock'), status: wlOk ? 'ok' : 'warn', advice: wlOk ? tr('env.advice.wakeLockOk') : tr('env.advice.wakeLockWarn') });
    var notifySupported = ('Notification' in window);
    var notifyGranted = notifySupported && Notification.permission === 'granted';
    checks.push({ key: 'notify', label: tr('env.label.notify'), status: notifyGranted ? 'ok' : 'warn', advice: notifySupported ? tr('env.advice.notifyOk') : tr('env.advice.notifyWarn') });
    var pdfOk = !!(window.pdfjsLib && typeof window.pdfjsLib.getDocument === 'function');
    checks.push({ key: 'pdfjs', label: tr('env.label.pdfjs'), status: pdfOk ? 'ok' : 'bad', advice: pdfOk ? tr('env.advice.pdfjsOk') : tr('env.advice.pdfjsBad') });
    var dlOk = !!(window.OfflineDL && typeof window.OfflineDL.bytesToBlobUrl === 'function');
    checks.push({ key: 'offlineDl', label: tr('env.label.offlineDl'), status: dlOk ? 'ok' : 'bad', advice: dlOk ? tr('env.advice.offlineDlOk') : tr('env.advice.offlineDlBad') });
    var baseOk = (typeof FileReader === 'function') && (typeof URL !== 'undefined' && typeof URL.createObjectURL === 'function') && (typeof TextEncoder === 'function');
    checks.push({ key: 'base', label: tr('env.label.base'), status: baseOk ? 'ok' : 'bad', advice: baseOk ? tr('env.advice.baseOk') : tr('env.advice.baseBad') });
    var coarse = window.matchMedia && window.matchMedia('(pointer: coarse)').matches;
    var runtime = (coarse ? 'Mobile' : 'Desktop') + ' · DPR ' + (window.devicePixelRatio || 1) + ' · ' + (document.documentElement.lang || navigator.language || '');
    checks.push({ key: 'runtime', label: tr('env.label.runtime'), status: 'ok', advice: runtime });
    checks.push({ key: 'network', label: tr('env.label.network'), status: 'ok', advice: tr('env.advice.network') });
    return checks;
  }
  function renderEnvCheck() {
    if (!el.envCheckList) return;
    el.envCheckList.innerHTML = '';
    var checks = collectEnvChecks();
    checks.forEach(function (c) {
      var li = document.createElement('li');
      li.className = 'env-check-item is-' + c.status;
      var dot = document.createElement('span');
      dot.className = 'env-check-dot';
      dot.setAttribute('aria-hidden', 'true');
      var main = document.createElement('span');
      main.className = 'env-check-main';
      var name = document.createElement('span');
      name.className = 'env-check-name';
      name.textContent = c.label;
      var st = document.createElement('span');
      st.className = 'env-check-status';
      var statusText = c.status === 'ok' ? tr('env.ok') : (c.status === 'warn' ? tr('env.warn') : tr('env.bad'));
      st.textContent = ' · ' + statusText;
      var adv = document.createElement('span');
      adv.className = 'env-check-advice';
      adv.textContent = c.advice;
      main.appendChild(name);
      main.appendChild(st);
      main.appendChild(adv);
      li.appendChild(dot);
      li.appendChild(main);
      el.envCheckList.appendChild(li);
    });
  }
  function openEnvCheck() {
    renderEnvCheck();
    if (el.envCheckModal) {
      el.envCheckModal.hidden = false;
      document.body.style.overflow = 'hidden';
      if (el.envCheckClose) el.envCheckClose.focus();
    }
  }
  function closeEnvCheck() {
    if (el.envCheckModal) {
      el.envCheckModal.hidden = true;
      if (document.body.style.overflow === 'hidden') document.body.style.overflow = '';
    }
  }

  // ---------- W 结果详情上一条 / 下一条 ----------
  function getDetailNavItems() {
    if (!Array.isArray(state.results)) return [];
    return state.results.filter(function (r) { return r && r.uid && !r.skipped; });
  }
  function updateDetailNav() {
    if (!el.detailPrevBtn || !el.detailNextBtn || !el.detailNavLabel) return;
    var items = getDetailNavItems();
    var uid = state.detailResult ? state.detailResult.uid : null;
    var idx = -1;
    if (uid) {
      for (var i = 0; i < items.length; i++) { if (items[i].uid === uid) { idx = i; break; } }
    }
    if (idx < 0) {
      el.detailPrevBtn.disabled = true;
      el.detailNextBtn.disabled = true;
      el.detailNavLabel.textContent = items.length ? ('0/' + items.length) : '';
      return;
    }
    el.detailPrevBtn.disabled = idx <= 0;
    el.detailNextBtn.disabled = idx >= items.length - 1;
    el.detailNavLabel.textContent = tr('detail.navLabel', { i: idx + 1, total: items.length });
  }
  function navigateDetail(delta) {
    var items = getDetailNavItems();
    var uid = state.detailResult ? state.detailResult.uid : null;
    var idx = -1;
    if (uid) {
      for (var i = 0; i < items.length; i++) { if (items[i].uid === uid) { idx = i; break; } }
    }
    if (idx < 0) return;
    var next = idx + delta;
    if (next < 0 || next >= items.length) return;
    openResultDetail(items[next].uid, null);
  }

'''
rep("B7-func-block",
    "  state.fileSort = loadFileSortPreference();",
    FUNC_BLOCK + "  state.fileSort = loadFileSortPreference();", 1)

tmp = PATH + ".tmp-v126"
with open(tmp, "w", encoding="utf-8") as f:
    f.write(s)
os.replace(tmp, PATH)
new_len = len(s.encode("utf-8"))
print("WROTE %s -> %d bytes (delta %+d)" % (PATH, new_len, new_len - orig_len))
print("SHA256", hashlib.sha256(s.encode("utf-8")).hexdigest())
