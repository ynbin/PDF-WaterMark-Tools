# -*- coding: utf-8 -*-
"""v1.22.0 事务性断言补丁：全部锚点命中且唯一才写回。"""
import re, sys, hashlib, os

PATH = "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
s = open(PATH, encoding="utf-8").read()
orig_len = len(s)
log = []

def rep(name, old, new, expect=1):
    global s
    c = s.count(old)
    if c != expect:
        print(f"[FAIL] {name}: count={c} expect={expect}")
        sys.exit(1)
    s = s.replace(old, new)
    log.append(f"OK  {name} (x{c})")

def resub(name, pattern, new, expect=1, flags=re.S):
    global s
    s2, n = re.subn(pattern, new, s, count=expect, flags=flags)
    if n != expect:
        print(f"[FAIL] {name}: regex subn={n} expect={expect}")
        sys.exit(1)
    s = s2
    log.append(f"OK  {name} (regex x{n})")

# ---------- P01 textarea ----------
rep("wmText input->textarea",
    '<input type="text" id="wmText" value="仅供内部使用" maxlength="60" data-i18n-placeholder="wm.textPlaceholder" placeholder="请输入水印文字">',
    '<textarea id="wmText" rows="2" maxlength="120" data-i18n-placeholder="wm.textPlaceholder" placeholder="请输入水印文字">仅供内部使用</textarea>')

# ---------- P01 布局 select（正则插在 err-text 的 </label> 后） ----------
layout_html = '''
        <label class="field">
          <span data-i18n="wm.layout">水印布局</span>
          <select id="wmLayout" aria-label="水印布局">
            <option value="tile" data-i18n="wm.layoutTile">平铺（默认）</option>
            <option value="center" data-i18n="wm.layoutCenter">居中单条</option>
          </select>
          <small data-i18n="wm.layoutHint">平铺为斜向重复；居中单条仅在页面中央绘制一条</small>
        </label>'''
resub("insert wmLayout select",
      r'(<em class="err" id="err-text"></em>\s*</label>)',
      lambda m: m.group(1) + layout_html, expect=1)

# ---------- P02 帮助弹窗两条 ----------
rep("help modal add 2 li",
    '<li><span data-i18n="help.keyboardSort">文件行键盘排序</span><kbd>Alt + ↑/↓</kbd></li>',
    '<li><span data-i18n="help.keyboardSort">文件行键盘排序</span><kbd>Alt + ↑/↓</kbd></li>\n'
    '      <li><span data-i18n="help.deleteFile">移除聚焦文件</span><kbd>Delete</kbd></li>\n'
    '      <li><span data-i18n="help.selectAllFiles">全选当前文件</span><kbd>Ctrl/⌘ + A</kbd></li>')

# ---------- P02 i18n zh ----------
rep("zh textPlaceholder",
    "'wm.textPlaceholder': '请输入水印文字',",
    "'wm.textPlaceholder': '支持换行与 {date} {time} {index} {original} {name}',")
rep("zh textHint + new keys",
    "'wm.textHint': '文字会斜向平铺在每一页上',",
    "'wm.textHint': '支持换行；{date}/{time}/{index}/{original}/{name} 会按每个文件替换',\n"
    "      'wm.layout': '水印布局',\n"
    "      'wm.layoutTile': '平铺（默认）',\n"
    "      'wm.layoutCenter': '居中单条',\n"
    "      'wm.layoutHint': '平铺为斜向重复；居中单条仅在页面中央绘制一条',\n"
    "      'help.deleteFile': '移除聚焦文件',\n"
    "      'help.selectAllFiles': '全选当前文件',\n"
    "      'run.leaveGuard': '正在生成水印文件，离开页面可能中断任务，确定离开吗？',")

# ---------- P02 i18n en ----------
rep("en textPlaceholder",
    "'wm.textPlaceholder': 'Enter watermark text',",
    "'wm.textPlaceholder': 'Supports line breaks and {date} {time} {index} {original} {name}',")
rep("en textHint + new keys",
    "'wm.textHint': 'Text is tiled diagonally on every page',",
    "'wm.textHint': 'Line breaks supported; {date}/{time}/{index}/{original}/{name} are replaced per file',\n"
    "      'wm.layout': 'Watermark layout',\n"
    "      'wm.layoutTile': 'Tiled (default)',\n"
    "      'wm.layoutCenter': 'Single centered',\n"
    "      'wm.layoutHint': 'Tiled repeats diagonally; centered draws one mark at page center',\n"
    "      'help.deleteFile': 'Remove focused file',\n"
    "      'help.selectAllFiles': 'Select all visible files',\n"
    "      'run.leaveGuard': 'Generation is in progress. Leaving may interrupt the task. Leave anyway?',")

# ---------- P03 el 缓存 ----------
rep("el cache wmLayout",
    "wmText: document.getElementById('wmText'),",
    "wmText: document.getElementById('wmText'),\n    wmLayout: document.getElementById('wmLayout'),")

# ---------- P03 readOpts ----------
rep("readOpts add layout",
    "color: normalizeColor(el.wmColor.value) || '#808080',",
    "color: normalizeColor(el.wmColor.value) || '#808080',\n      layout: el.wmLayout ? el.wmLayout.value : 'tile',")

# ---------- P03 normalize ----------
rep("normalize slice 120 + layout var",
    "var text = typeof s.text === 'string' ? s.text.trim().slice(0, 60) : '';",
    "var text = typeof s.text === 'string' ? s.text.trim().slice(0, 120) : '';\n    var layout = s.layout === 'center' ? 'center' : 'tile';")
resub("normalize return layout",
      r'(angle: clampWmNumber\(s\.angle, -360, 360, 45\),\s*)color: color(\s*\})',
      lambda m: m.group(1) + "color: color,\n        layout: layout" + m.group(2), expect=1)

# ---------- P03 collect ----------
resub("collect add layout",
      r'(angle: parseFloat\(el\.wmAngle\.value\),\s*)color: normalizeColor\(el\.wmColor\.value\) \|\| \'#808080\'(\s*\})',
      lambda m: m.group(1) + "color: normalizeColor(el.wmColor.value) || '#808080',\n        layout: el.wmLayout ? el.wmLayout.value : 'tile'" + m.group(2), expect=1)

# ---------- P03 applyWm ----------
rep("applyWm backfill layout",
    "el.wmColorPicker.value = settings.color;",
    "el.wmColorPicker.value = settings.color;\n    if (el.wmLayout) el.wmLayout.value = settings.layout || 'tile';")

# ---------- P03b wmLayout 加入参数事件绑定（否则切换不持久化/不刷新预览） ----------
rep("bind wmLayout input/change",
    "['wmText', 'wmFontSize', 'wmSpacing', 'wmOpacity', 'wmAngle', 'wmColor', 'dpi']",
    "['wmText', 'wmLayout', 'wmFontSize', 'wmSpacing', 'wmOpacity', 'wmAngle', 'wmColor', 'dpi']")

# ---------- P05 调用层占位符 ----------
rep("preview apply with template",
    "await window.Watermark.apply(raw, opts)",
    "await window.Watermark.apply(raw, withRenderedWmText(opts, buildPreviewWmContext()))")
rep("generate apply with template",
    "await window.Watermark.apply(canvases[p], opts)",
    "await window.Watermark.apply(canvases[p], withRenderedWmText(opts, buildItemWmContext(item, index)))")

# ---------- P06 离开保护：updateRunState 末尾调用 ----------
rep("updateRunState guard call",
    "if (el.importConfigBtn) el.importConfigBtn.disabled = state.running;",
    "if (el.importConfigBtn) el.importConfigBtn.disabled = state.running;\n    updateBeforeUnloadGuard();")
rep("updateRunState disable wmLayout",
    "if (el.wmPresetSaveBtn) el.wmPresetSaveBtn.disabled = state.running;",
    "if (el.wmPresetSaveBtn) el.wmPresetSaveBtn.disabled = state.running;\n    if (el.wmLayout) el.wmLayout.disabled = state.running;")

# ---------- P07 ARIA 联动 ----------
aria_new = '''    var ERR_FIELD_MAP = {
      text: 'wmText', fontSize: 'wmFontSize', spacing: 'wmSpacing', opacity: 'wmOpacity',
      angle: 'wmAngle', color: 'wmColor', pdfNameTemplate: 'pdfNameTemplate',
      zipNameTemplate: 'zipNameTemplate', pdfOpenPassword: 'pdfOpenPassword',
      pdfOpenPasswordConfirm: 'pdfOpenPasswordConfirm', pdfOwnerPassword: 'pdfOwnerPassword',
      pdfOwnerPasswordConfirm: 'pdfOwnerPasswordConfirm'
    };
    for (var key in errEls) {
      if (Object.prototype.hasOwnProperty.call(errEls, key)) {
        var errMsg = errors[key] || '';
        errEls[key].textContent = errMsg;
        var inputId = ERR_FIELD_MAP[key] || key;
        var inputEl = document.getElementById(inputId);
        if (inputEl) {
          if (errMsg) {
            inputEl.setAttribute('aria-invalid', 'true');
            inputEl.setAttribute('aria-describedby', errEls[key].id);
          } else {
            inputEl.removeAttribute('aria-invalid');
            if (inputEl.getAttribute('aria-describedby') === errEls[key].id) {
              inputEl.removeAttribute('aria-describedby');
            }
          }
        }
      }
    }'''
resub("validate aria loop",
      r"for \(var key in errEls\) \{.*?errEls\[key\]\.textContent = errors\[key\] \|\| '';\s*\}\s*\}",
      aria_new, expect=1)

# ---------- P07b 命名模板由 validateNameTemplates 独立渲染，补 ARIA 联动 ----------
rep("validateNameTemplates pdf aria",
    "if (errEls.pdfNameTemplate) errEls.pdfNameTemplate.textContent = errors.pdfNameTemplate || '';",
    "function syncNameAria(errEl, inputId, msg) {\n"
    "        if (!errEl) return;\n"
    "        errEl.textContent = msg || '';\n"
    "        var inputEl = document.getElementById(inputId);\n"
    "        if (!inputEl) return;\n"
    "        if (msg) {\n"
    "          inputEl.setAttribute('aria-invalid', 'true');\n"
    "          inputEl.setAttribute('aria-describedby', errEl.id);\n"
    "        } else {\n"
    "          inputEl.removeAttribute('aria-invalid');\n"
    "          if (inputEl.getAttribute('aria-describedby') === errEl.id) inputEl.removeAttribute('aria-describedby');\n"
    "        }\n"
    "      }\n"
    "      syncNameAria(errEls.pdfNameTemplate, 'pdfNameTemplate', errors.pdfNameTemplate);")
rep("validateNameTemplates zip aria",
    "if (errEls.zipNameTemplate) errEls.zipNameTemplate.textContent = errors.zipNameTemplate || '';",
    "syncNameAria(errEls.zipNameTemplate, 'zipNameTemplate', errors.zipNameTemplate);")

# ---------- P08 队列键盘：新增监听器 ----------
keydown_new = '''    el.fileList.addEventListener('keydown', function (e) {
      if (state.running) return;
      var row = e.target.closest ? e.target.closest('.file-item') : null;
      if (e.key === 'Delete' && row) {
        e.preventDefault();
        var delId = row.getAttribute('data-id');
        var rows = el.fileList.querySelectorAll('.file-item');
        var delIdx = -1;
        for (var di = 0; di < rows.length; di++) { if (rows[di] === row) { delIdx = di; break; } }
        removeFileById(delId);
        var remain = el.fileList.querySelectorAll('.file-item');
        var focusIdx = Math.min(delIdx, remain.length - 1);
        if (focusIdx >= 0 && remain[focusIdx]) remain[focusIdx].focus();
        return;
      }
      if ((e.ctrlKey || e.metaKey) && (e.key === 'a' || e.key === 'A')) {
        e.preventDefault();
        toggleAllVisibleFiles(true);
      }
    });

    el.fileList.addEventListener('keydown', function (e) {'''
rep("fileList keydown add Delete/CtrlA",
    "el.fileList.addEventListener('keydown', function (e) {",
    keydown_new)

# ---------- 新增辅助函数块（插在 clearFiles 前，函数声明提升） ----------
helpers = r'''  // ===== v1.22 水印占位符 / 离开保护 / 队列删除 辅助函数 =====
  function renderWmTextTemplate(text, ctx) {
    text = String(text == null ? '' : text);
    if (!text) return text;
    ctx = ctx || {};
    function pad2(n) { n = String(n); return n.length < 2 ? '0' + n : n; }
    var now = new Date();
    var dateStr = ctx.date || (now.getFullYear() + '-' + pad2(now.getMonth() + 1) + '-' + pad2(now.getDate()));
    var timeStr = ctx.time || (pad2(now.getHours()) + ':' + pad2(now.getMinutes()));
    var orig = ctx.original || '';
    var name = ctx.name || '';
    var idx = ctx.index;
    return text.replace(/\{([a-zA-Z]+)(?::(\d+))?\}/g, function (m, key, width) {
      switch (key.toLowerCase()) {
        case 'date': return dateStr;
        case 'time': return timeStr;
        case 'original': return orig;
        case 'name': return name;
        case 'index':
          if (idx == null) return m;
          var n = Number(idx) + 1;
          if (width) { var s = String(n); while (s.length < parseInt(width, 10)) s = '0' + s; return s; }
          return String(n);
        default: return m;
      }
    });
  }

  function withRenderedWmText(opts, ctx) {
    var out = {};
    for (var k in opts) {
      if (Object.prototype.hasOwnProperty.call(opts, k)) out[k] = opts[k];
    }
    out.text = renderWmTextTemplate(opts.text, ctx);
    return out;
  }

  function stripExt(name) {
    return String(name || '').replace(/\.[^.]+$/, '');
  }

  function buildItemWmContext(item, index) {
    var fname = (item && item.file && item.file.name) || (item && item.name) || '';
    return { name: fname, original: stripExt(fname), index: index };
  }

  function buildPreviewWmContext() {
    var first = (state.files && state.files[0]) || null;
    var fname = first && first.file ? first.file.name : (first && first.name) || '';
    return { name: fname, original: stripExt(fname), index: 0 };
  }

  function updateBeforeUnloadGuard() {
    if (state.running) {
      if (!window.onbeforeunload) {
        window.onbeforeunload = function () { return tr('run.leaveGuard'); };
      }
    } else if (window.onbeforeunload) {
      window.onbeforeunload = null;
    }
  }

  function removeFileById(id) {
    if (state.running) return;
    var idx = -1;
    for (var i = 0; i < state.files.length; i++) {
      if (String(state.files[i].id) === String(id)) { idx = i; break; }
    }
    if (idx < 0) return;
    var removed = state.files[idx];
    try {
      if (removed) {
        ['objectUrl', 'url', 'previewUrl'].forEach(function (f) {
          var u = removed[f];
          if (typeof u === 'string' && u.indexOf('blob:') === 0) { try { URL.revokeObjectURL(u); } catch (e) {} }
        });
      }
    } catch (e) {}
    state.files.splice(idx, 1);
    delete state.selectedFiles[String(id)];
    state.queueHealth = null;
    renderFileList();
    renderQueueHealth();
    updateNamePreview();
    schedulePreview();
    updateRunState();
  }

  function clearFiles() {'''
rep("insert helper block before clearFiles",
    "function clearFiles() {",
    helpers)

# ---------- P04 引擎 apply 整体替换（区间） ----------
engine_new = r'''  function apply(canvas, opts) {
    if (!canvas || !canvas.width || !canvas.height) {
      throw new Error('无效的页面画布');
    }
    opts = opts || {};
    var text = opts.text == null ? '' : String(opts.text);
    var w = canvas.width, h = canvas.height;

    // 1) 输出画布：白底 + 原页面（不改动传入的 canvas）
    var out = document.createElement('canvas');
    out.width = w;
    out.height = h;
    var octx = out.getContext('2d');
    octx.fillStyle = '#ffffff';
    octx.fillRect(0, 0, w, h);
    octx.drawImage(canvas, 0, 0);
    if (!text) return out;

    // 2) 透明水印层
    var layer = document.createElement('canvas');
    layer.width = w;
    layer.height = h;
    var lctx = layer.getContext('2d');

    var fontPct = numOr(opts.font_size_pct != null ? opts.font_size_pct : opts.fontSizePct, 4);
    var baseSize = Math.max(8, w * fontPct / 100);
    lctx.font = baseSize + 'px ' + FONT_STACK;
    lctx.textAlign = 'center';
    lctx.textBaseline = 'middle';
    lctx.fillStyle = '#' + (function (c) {
      return byteToHex(c.r) + byteToHex(c.g) + byteToHex(c.b);
    })(hexToRgb(opts.color == null ? DEFAULT_COLOR : opts.color));

    var angle = numOr(opts.angle, 45) * Math.PI / 180;
    var spacingPct = numOr(opts.spacing_pct != null ? opts.spacing_pct : opts.spacingPct, 32);
    var spacing = Math.max(baseSize, w * spacingPct / 100);
    var layout = opts.layout === 'center' ? 'center' : 'tile';
    var lines = text.split(/\r\n|\r|\n/);
    var lineHeight = 1.25;

    // 以 (x,y) 为多行块中心绘制；单行时与旧版 fillText(text,0,0) 等价
    function drawBlock(x, y, size) {
      lctx.font = size + 'px ' + FONT_STACK;
      var lh = size * lineHeight;
      var totalH = (lines.length - 1) * lh;
      for (var li = 0; li < lines.length; li++) {
        lctx.fillText(lines[li], x, y - totalH / 2 + li * lh);
      }
    }

    if (layout === 'center') {
      // 居中单条：按文本块宽度自适应字号，上限为页宽 72%
      var centerSize = baseSize;
      lctx.font = centerSize + 'px ' + FONT_STACK;
      var widest = 0;
      for (var wi = 0; wi < lines.length; wi++) {
        widest = Math.max(widest, lctx.measureText(lines[wi]).width);
      }
      if (widest > w * 0.72 && widest > 0) {
        centerSize = Math.max(10, centerSize * (w * 0.72) / widest);
      }
      lctx.save();
      lctx.translate(w / 2, h / 2);
      lctx.rotate(angle);
      drawBlock(0, 0, centerSize);
      lctx.restore();
    } else {
      // 平铺：保持 v1.21 网格斜向重复（默认布局，行为兼容）
      for (var y = -spacing; y < h + spacing; y += spacing) {
        for (var x = -spacing; x < w + spacing; x += spacing) {
          lctx.save();
          lctx.translate(x, y);
          lctx.rotate(angle);
          drawBlock(0, 0, baseSize);
          lctx.restore();
        }
      }
    }

    // 3) 按透明度把水印层合成到白底页面
    octx.save();
    octx.globalAlpha = clamp01(opts.opacity == null ? 0.18 : opts.opacity);
    octx.drawImage(layer, 0, 0);
    octx.restore();
    return out;
  }

'''
a = s.find('  function apply(canvas, opts) {')
b = s.find('  global.Watermark = {', a)
if a < 0 or b < 0 or b <= a:
    print("[FAIL] engine span locate", a, b); sys.exit(1)
s = s[:a] + engine_new + s[b:]
log.append("OK  engine apply replaced (span)")

# ---------- P09 版本号 ----------
rep("version v1.21.0 -> v1.22.0", "v1.21.0", "v1.22.0", expect=4)

# ---------- 写回 ----------
open(PATH, "w", encoding="utf-8").write(s)
print("\n".join(log))
print("orig chars:", orig_len, "-> new chars:", len(s))
print("sha256:", hashlib.sha256(s.encode("utf-8")).hexdigest())
print("bytes:", os.path.getsize(PATH))
