# -*- coding: utf-8 -*-
"""v1.27.0 阶段2：el 缓存 + 五方案 JS 函数 + 事件绑定 + Esc + 详情填充适配。事务性。"""
import sys, hashlib

PATH = "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
s = open(PATH, encoding="utf-8").read()
edits = []

def E(name, old, new, exp=1):
    edits.append((name, old, new, exp))

# ---------- el 缓存 ----------
E("el-P-csv",
"    exportHistoryBtn: document.getElementById('exportHistoryBtn'),\n    importHistoryBtn:",
"    exportHistoryBtn: document.getElementById('exportHistoryBtn'),\n    exportHistoryCsvBtn: document.getElementById('exportHistoryCsvBtn'),\n    importHistoryBtn:")

E("el-Q-detail",
"    detailSha256: document.getElementById('detailSha256'),",
"    detailSha256: document.getElementById('detailSha256'),\n    detailOutputNameText: document.getElementById('detailOutputNameText'),\n    detailCopyNameBtn: document.getElementById('detailCopyNameBtn'),\n    detailCopyShaBtn: document.getElementById('detailCopyShaBtn'),")

E("el-N-config",
"    envCheckClose: document.getElementById('envCheckClose'),",
"    envCheckClose: document.getElementById('envCheckClose'),\n    configPreviewModal: document.getElementById('configPreviewModal'),\n    configPreviewTitle: document.getElementById('configPreviewTitle'),\n    configPreviewBody: document.getElementById('configPreviewBody'),\n    configPreviewClose: document.getElementById('configPreviewClose'),\n    configPreviewCancel: document.getElementById('configPreviewCancel'),\n    configPreviewConfirm: document.getElementById('configPreviewConfirm'),")

E("el-X-clean",
"    clearBtn: document.getElementById('clearBtn'),",
"    clearBtn: document.getElementById('clearBtn'),\n    cleanDoneFilesBtn: document.getElementById('cleanDoneFilesBtn'),")

E("el-J-preview",
"    previewZoomResetBtn: document.getElementById('previewZoomResetBtn'),",
"    previewZoomResetBtn: document.getElementById('previewZoomResetBtn'),\n    previewExportPngBtn: document.getElementById('previewExportPngBtn'),")

# ---------- Q populate 输出名写 span ----------
E("Q-populate-name",
"    el.detailOutputName.textContent = item.name || '';",
"    if (el.detailOutputNameText) el.detailOutputNameText.textContent = item.name || '';")

# ---------- P renderRunHistory 行内删除按钮 ----------
E("P-render-delete-btn",
"""      row.appendChild(main);
      if (item.zipName) {""",
"""      row.appendChild(main);
      var delBtn = document.createElement('button');
      delBtn.type = 'button';
      delBtn.className = 'btn btn-text btn-small history-delete-btn';
      delBtn.textContent = tr('history.delete');
      delBtn.setAttribute('data-id', String(item.id || ''));
      delBtn.setAttribute('aria-label', tr('history.deleteAria'));
      row.appendChild(delBtn);
      if (item.zipName) {""")

# ---------- P 函数：单条删除 + 历史 CSV ----------
E("P-functions",
"""  function clearRunHistory() {
    if (!window.confirm(tr('history.clearConfirm'))) return;
    state.history = [];
    persistRunHistory();
    renderRunHistory();
    setStatus('history.cleared', null, 'success');
  }""",
"""  function clearRunHistory() {
    if (!window.confirm(tr('history.clearConfirm'))) return;
    state.history = [];
    persistRunHistory();
    renderRunHistory();
    setStatus('history.cleared', null, 'success');
  }

  function deleteHistoryRecord(id) {
    if (id == null || id === '') return;
    var idx = -1;
    for (var i = 0; i < state.history.length; i++) {
      if (String(state.history[i].id) === String(id)) { idx = i; break; }
    }
    if (idx < 0) return;
    if (!window.confirm(tr('history.deleteConfirm'))) return;
    state.history.splice(idx, 1);
    persistRunHistory();
    renderRunHistory();
    setStatus('history.deleted', null, 'success');
  }

  function exportRunHistoryCsv() {
    if (!state.history.length) {
      setStatus('history.csvEmpty', null, 'warn');
      return;
    }
    var rows = [[
      '时间', '版本', '触发', '成功', '总数', '失败', '跳过', '取消', '输出字节', '耗时毫秒', 'ZIP'
    ]];
    state.history.forEach(function (item) {
      var triggerText = item.trigger === 'retry' ? tr('history.triggerRetry') : tr('history.triggerGenerate');
      rows.push([
        item.finishedAt || item.startedAt || '',
        item.version || '',
        triggerText,
        item.ok || 0,
        item.total || 0,
        item.failed || 0,
        item.skipped || 0,
        item.cancelled ? 1 : 0,
        item.bytes || 0,
        item.durationMs || 0,
        item.zipName || ''
      ]);
    });
    var csv = '\\uFEFF' + rows.map(function (row) { return row.map(csvEscape).join(','); }).join('\\r\\n');
    var filename = 'run-history_' + stamp() + '.csv';
    if (downloadTextFile(filename, csv, 'text/csv;charset=utf-8')) {
      setStatus('history.exported', { name: filename }, 'success');
    } else {
      setStatus('status.configError', null, 'error');
    }
  }""")

# ---------- N importConfigFile 改为预览闸门 ----------
E("N-import-gate",
"        applyConfig(data);",
"        openConfigPreview(data);")

# ---------- N 预览函数（插在 importConfigFile 之后） ----------
E("N-functions",
"""    reader.onerror = function () {
      if (el.configStatus) el.configStatus.textContent = tr('config.errorRead');
      setStatus('status.configError', null, 'error');
    };
    reader.readAsText(file);
  }""",
"""    reader.onerror = function () {
      if (el.configStatus) el.configStatus.textContent = tr('config.errorRead');
      setStatus('status.configError', null, 'error');
    };
    reader.readAsText(file);
  }

  function buildConfigPreview(data) {
    var rows = [];
    var errors = [];
    var schemaOk = !!(data && data.app === 'image-pdf-watermark-tool' && data.schema === CONFIG_SCHEMA);
    if (!schemaOk) errors.push(tr('config.previewError'));
    function addRow(label, value, status) { rows.push({ label: label, value: value, status: status }); }
    if (data && data.language) {
      if (data.language === 'zh' || data.language === 'en') addRow(tr('config.previewSectionLang'), data.language, 'ok');
      else addRow(tr('config.previewSectionLang'), String(data.language), 'warn');
    } else {
      addRow(tr('config.previewSectionLang'), tr('config.previewMissing'), 'warn');
    }
    if (data && data.dpi != null) {
      if (['150', '200', '300'].indexOf(String(data.dpi)) >= 0) addRow(tr('config.previewSectionDpi'), String(data.dpi), 'ok');
      else addRow(tr('config.previewSectionDpi'), String(data.dpi), 'warn');
    } else {
      addRow(tr('config.previewSectionDpi'), tr('config.previewMissing'), 'warn');
    }
    if (data && data.watermark) {
      var wm = normalizeWmSettings(data.watermark);
      if (wm) {
        var s = wm.settings;
        addRow(tr('config.previewSectionWm'), s.text + ' · ' + s.angle + '° · ' + Math.round(s.opacity * 100) + '%', 'ok');
      } else {
        addRow(tr('config.previewSectionWm'), tr('config.previewError'), 'bad');
        errors.push(tr('config.previewError'));
      }
    } else {
      addRow(tr('config.previewSectionWm'), tr('config.previewMissing'), 'warn');
    }
    if (data && data.naming) {
      var nm = normalizeNameSettings(data.naming);
      if (nm) addRow(tr('config.previewSectionName'), nm.pdfTemplate + ' / ' + nm.zipTemplate, 'ok');
      else {
        addRow(tr('config.previewSectionName'), tr('config.previewError'), 'bad');
        errors.push(tr('config.previewError'));
      }
    } else {
      addRow(tr('config.previewSectionName'), tr('config.previewMissing'), 'warn');
    }
    if (data && Array.isArray(data.customWatermarkPresets)) {
      addRow(tr('config.previewSectionPresets'), String(data.customWatermarkPresets.length), 'ok');
    }
    return { valid: schemaOk && errors.length === 0, rows: rows };
  }

  function openConfigPreview(data) {
    state.pendingConfig = data;
    var preview = buildConfigPreview(data);
    if (el.configPreviewBody) {
      el.configPreviewBody.textContent = '';
      preview.rows.forEach(function (r) {
        var li = document.createElement('li');
        li.className = 'config-preview-item is-' + (r.status === 'ok' ? 'ok' : (r.status === 'warn' ? 'warn' : 'bad'));
        var dot = document.createElement('span');
        dot.className = 'config-preview-dot';
        var main = document.createElement('div');
        main.className = 'config-preview-main';
        var name = document.createElement('div');
        name.className = 'config-preview-name';
        name.textContent = r.label;
        var val = document.createElement('div');
        val.className = 'config-preview-value';
        val.textContent = r.value;
        main.appendChild(name);
        main.appendChild(val);
        li.appendChild(dot);
        li.appendChild(main);
        el.configPreviewBody.appendChild(li);
      });
    }
    if (el.configPreviewConfirm) el.configPreviewConfirm.disabled = !preview.valid;
    if (el.configPreviewModal) el.configPreviewModal.hidden = false;
    document.body.style.overflow = 'hidden';
    if (el.configPreviewConfirm && preview.valid) el.configPreviewConfirm.focus();
    else if (el.configPreviewClose) el.configPreviewClose.focus();
  }

  function closeConfigPreview() {
    if (!el.configPreviewModal || el.configPreviewModal.hidden) return;
    el.configPreviewModal.hidden = true;
    state.pendingConfig = null;
    document.body.style.overflow = '';
  }

  function confirmConfigImport() {
    var data = state.pendingConfig;
    if (!data) { closeConfigPreview(); return; }
    closeConfigPreview();
    try {
      applyConfig(data);
    } catch (e) {
      if (el.configStatus) el.configStatus.textContent = tr('config.errorInvalid');
      setStatus('status.configError', null, 'error');
    }
  }""")

# ---------- X 队列清理函数（clearFiles 之前） ----------
E("X-functions",
"""  function clearFiles() {
    if (state.running) return;""",
"""  function getSucceededSourceNameSet() {
    var exact = {};
    state.results.forEach(function (r) {
      if (r && r.ok && !r.skipped && r.sourceName) exact[String(r.sourceName)] = true;
    });
    return exact;
  }

  function cleanSucceededQueueFiles() {
    if (state.running) return;
    var successNames = getSucceededSourceNameSet();
    var matched = [];
    state.files.forEach(function (f) {
      if (successNames[String(f.name || '')]) matched.push(f);
    });
    if (!matched.length) {
      setStatus('file.cleanDoneNone', null, 'warn');
      return;
    }
    if (!window.confirm(tr('file.cleanDoneConfirm', { n: matched.length }))) return;
    matched.forEach(function (removed) {
      try {
        ['objectUrl', 'url', 'previewUrl'].forEach(function (f) {
          var u = removed[f];
          if (typeof u === 'string' && u.indexOf('blob:') === 0) { try { URL.revokeObjectURL(u); } catch (e) {} }
        });
      } catch (e) {}
      delete state.selectedFiles[String(removed.id)];
    });
    var ids = {};
    matched.forEach(function (f) { ids[String(f.id)] = true; });
    state.files = state.files.filter(function (f) { return !ids[String(f.id)]; });
    state.queueHealth = null;
    renderFileList();
    renderQueueHealth();
    updateNamePreview();
    schedulePreview();
    updateRunState();
    updateSteps();
    setStatus('file.cleanDoneDone', { n: matched.length }, 'success');
  }

  function clearFiles() {
    if (state.running) return;""")

# ---------- J 预览导出函数（resetPreviewZoom 之后） ----------
E("J-function",
"""  function resetPreviewZoom() {
    if (!state.previewCanvases.length) return;
    state.previewScale = 1;
    renderPreviewPage();
  }""",
"""  function resetPreviewZoom() {
    if (!state.previewCanvases.length) return;
    state.previewScale = 1;
    renderPreviewPage();
  }

  function exportPreviewPng() {
    var canvas = el.previewStage ? el.previewStage.querySelector('canvas') : null;
    if (!canvas) {
      setStatus('preview.exportEmpty', null, 'warn');
      return;
    }
    try {
      var url = canvas.toDataURL('image/png');
      var a = document.createElement('a');
      a.href = url;
      a.download = 'watermark-preview_' + stamp() + '.png';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setStatus('preview.exported', null, 'success');
    } catch (e) {
      setStatus('preview.exportFail', null, 'error');
    }
  }""")

# ---------- Q 复制函数（copyErrorDiagnostic 之后） ----------
E("Q-function",
"""  async function copyErrorDiagnostic(btn) {
    var ok = await copyTextToClipboard(buildErrorDiagnostic(btn));
    setStatus(ok ? 'status.errorCopied' : 'status.errorCopyFailed', null, ok ? 'success' : 'error');
  }""",
"""  async function copyErrorDiagnostic(btn) {
    var ok = await copyTextToClipboard(buildErrorDiagnostic(btn));
    setStatus(ok ? 'status.errorCopied' : 'status.errorCopyFailed', null, ok ? 'success' : 'error');
  }

  async function copyDetailField(kind) {
    var item = state.detailResult;
    if (!item) return;
    var text = kind === 'sha' ? (item.sha256 || '') : (item.name || '');
    if (!text) {
      setStatus('detail.copyEmpty', null, 'warn');
      return;
    }
    var ok = await copyTextToClipboard(text);
    if (ok) setStatus(kind === 'sha' ? 'detail.copiedSha' : 'detail.copiedName', null, 'success');
    else setStatus('status.errorCopyFailed', null, 'error');
  }""")

# ---------- bindEvents：P 历史 CSV + 列表委托 ----------
E("bind-P",
"""    if (el.historyInput) el.historyInput.addEventListener('change', function () {
      var file = el.historyInput.files && el.historyInput.files[0];
      if (file) importHistoryFile(file);
      el.historyInput.value = '';
    });""",
"""    if (el.historyInput) el.historyInput.addEventListener('change', function () {
      var file = el.historyInput.files && el.historyInput.files[0];
      if (file) importHistoryFile(file);
      el.historyInput.value = '';
    });
    if (el.exportHistoryCsvBtn) el.exportHistoryCsvBtn.addEventListener('click', exportRunHistoryCsv);
    if (el.historyList) {
      el.historyList.addEventListener('click', function (e) {
        var del = e.target.closest ? e.target.closest('.history-delete-btn') : null;
        if (del) deleteHistoryRecord(del.getAttribute('data-id'));
      });
    }""")

# ---------- bindEvents：Q 详情复制 ----------
E("bind-Q",
"""    if (el.detailRandomPwCopy) {
      el.detailRandomPwCopy.addEventListener('click', copyDetailRandomPassword);
    }""",
"""    if (el.detailRandomPwCopy) {
      el.detailRandomPwCopy.addEventListener('click', copyDetailRandomPassword);
    }
    if (el.detailCopyShaBtn) el.detailCopyShaBtn.addEventListener('click', function () { copyDetailField('sha'); });
    if (el.detailCopyNameBtn) el.detailCopyNameBtn.addEventListener('click', function () { copyDetailField('name'); });""")

# ---------- bindEvents：N 配置预览 ----------
E("bind-N",
"""    if (el.configInput) {
      el.configInput.addEventListener('change', function (e) {
        var file = e.target.files && e.target.files[0];
        if (file) importConfigFile(file);
        e.target.value = '';
      });
    }""",
"""    if (el.configInput) {
      el.configInput.addEventListener('change', function (e) {
        var file = e.target.files && e.target.files[0];
        if (file) importConfigFile(file);
        e.target.value = '';
      });
    }
    if (el.configPreviewConfirm) el.configPreviewConfirm.addEventListener('click', confirmConfigImport);
    if (el.configPreviewCancel) el.configPreviewCancel.addEventListener('click', closeConfigPreview);
    if (el.configPreviewClose) el.configPreviewClose.addEventListener('click', closeConfigPreview);
    if (el.configPreviewModal) el.configPreviewModal.addEventListener('click', function (event) { if (event.target === el.configPreviewModal) closeConfigPreview(); });
    initModalFocusTrap(el.configPreviewModal);""")

# ---------- bindEvents：X 队列清理 ----------
E("bind-X",
"    el.clearBtn.addEventListener('click', clearFiles);",
"    el.clearBtn.addEventListener('click', clearFiles);\n    if (el.cleanDoneFilesBtn) el.cleanDoneFilesBtn.addEventListener('click', cleanSucceededQueueFiles);")

# ---------- bindEvents：J 预览导出 ----------
E("bind-J",
"    if (el.previewZoomResetBtn) el.previewZoomResetBtn.addEventListener('click', resetPreviewZoom);",
"    if (el.previewZoomResetBtn) el.previewZoomResetBtn.addEventListener('click', resetPreviewZoom);\n    if (el.previewExportPngBtn) el.previewExportPngBtn.addEventListener('click', exportPreviewPng);")

# ---------- Esc：N 配置预览优先关闭 ----------
E("esc-N",
"""        if (el.envCheckModal && !el.envCheckModal.hidden) {
          closeEnvCheck();
          return;
        }""",
"""        if (el.configPreviewModal && !el.configPreviewModal.hidden) {
          closeConfigPreview();
          return;
        }
        if (el.envCheckModal && !el.envCheckModal.hidden) {
          closeEnvCheck();
          return;
        }""")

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
