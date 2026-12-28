#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.16.0 断言式补丁：在 v1.15.0 工作主文件上加入 PDF 加密与 SHA-256 指纹。"""
import hashlib
import re
import shutil
import sys
from pathlib import Path

PROJECT = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版')
TARGET = PROJECT / 'pdf-watermark-tool.html'
BACKUP = Path('/tmp/v116-build/before-v116.html')
UMD = Path('/tmp/v116-build/node_modules/@pdfsmaller/pdf-encrypt/dist/pdf-encrypt.umd.js')

shutil.copy2(TARGET, BACKUP)
html = TARGET.read_text(encoding='utf-8')
original_len = len(html)

REPLACEMENTS = []


def add(name, old, new, count=1):
    REPLACEMENTS.append((name, old, new, count))


# ============ 1. CSS ============
CSS = """
/* ===== v1.16.0 PDF 加密与完整性 ===== */
.security-field{margin-top:4px;}
.security-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px 16px;align-items:start;}
.security-grid .field-wide{grid-column:1/-1;}
.security-grid [hidden]{display:none !important;}
.perm-checks{display:flex;flex-wrap:wrap;gap:8px 18px;margin-top:6px;}
.perm-checks label{display:inline-flex;align-items:center;gap:6px;font-size:13px;font-weight:400;}
.security-note{margin:2px 0 0;line-height:1.6;}
.detail-sha256{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12px;word-break:break-all;}
.result-enc-badge{display:inline-block;margin-left:6px;padding:1px 7px;border-radius:10px;font-size:11px;background:rgba(120,120,120,.16);white-space:nowrap;}
</style>"""
add('css', '</style>', CSS)

# ============ 2. 输出区安全卡片 ============
SEC_HTML = """        <small data-i18n="dpi.hint">越高越清晰，生成耗时和文件体积也越大</small>
      </label>
      <div class="field field-wide security-field">
        <span data-i18n="sec.security">PDF 加密与完整性</span>
        <div class="security-grid">
          <label class="field">
            <span data-i18n="security.modeLabel">加密方式</span>
            <select id="pdfSecurityMode" data-i18n-aria="security.modeLabel" aria-label="加密方式">
              <option value="none" selected data-i18n="security.modeNone">不加密（默认，兼容旧版）</option>
              <option value="open-password" data-i18n="security.modeOpen">AES-256 打开密码（推荐）</option>
              <option value="permissions" data-i18n="security.modePerm">仅权限声明（无打开密码）</option>
            </select>
            <small data-i18n="security.modeHint">打开密码是真正的内容加密；权限声明由阅读器自觉执行，可被绕过。密码仅在本次生成时使用，不会保存到本机。</small>
          </label>
          <label class="field" id="openPwField" hidden>
            <span data-i18n="security.openPwLabel">打开密码（至少 6 位）</span>
            <input type="password" id="pdfOpenPassword" autocomplete="new-password" maxlength="128" data-i18n-aria="security.openPwLabel" aria-label="打开密码">
            <em class="err" id="err-pdfOpenPassword"></em>
          </label>
          <label class="field" id="openPwConfirmField" hidden>
            <span data-i18n="security.openPwConfirmLabel">确认打开密码</span>
            <input type="password" id="pdfOpenPasswordConfirm" autocomplete="new-password" maxlength="128" data-i18n-aria="security.openPwConfirmLabel" aria-label="确认打开密码">
            <em class="err" id="err-pdfOpenPasswordConfirm"></em>
          </label>
          <label class="field" id="ownerPwField" hidden>
            <span data-i18n="security.ownerPwLabel">权限管理密码（所有者，至少 6 位）</span>
            <input type="password" id="pdfOwnerPassword" autocomplete="new-password" maxlength="128" data-i18n-aria="security.ownerPwLabel" aria-label="所有者密码">
            <em class="err" id="err-pdfOwnerPassword"></em>
          </label>
          <label class="field" id="ownerPwConfirmField" hidden>
            <span data-i18n="security.ownerPwConfirmLabel">确认所有者密码</span>
            <input type="password" id="pdfOwnerPasswordConfirm" autocomplete="new-password" maxlength="128" data-i18n-aria="security.ownerPwConfirmLabel" aria-label="确认所有者密码">
            <em class="err" id="err-pdfOwnerPasswordConfirm"></em>
          </label>
          <div class="field field-wide" id="permOptionsField" hidden>
            <span data-i18n="security.permsLabel">权限声明（阅读器自觉执行，可被绕过）</span>
            <div class="perm-checks">
              <label><input type="checkbox" id="permAllowPrinting" checked> <span data-i18n="security.permPrint">允许打印</span></label>
              <label><input type="checkbox" id="permAllowCopying"> <span data-i18n="security.permCopy">允许复制内容</span></label>
              <label><input type="checkbox" id="permAllowModifying"> <span data-i18n="security.permModify">允许修改</span></label>
              <label><input type="checkbox" id="permAllowAnnotating"> <span data-i18n="security.permAnnotate">允许批注</span></label>
              <label><input type="checkbox" id="permAllowForms"> <span data-i18n="security.permForms">允许填写表单</span></label>
              <label><input type="checkbox" id="permAllowAssembly"> <span data-i18n="security.permAssembly">允许文档组装</span></label>
            </div>
          </div>
          <p class="note security-note" data-i18n="security.note">说明：打开密码模式下没有密码无法打开 PDF；权限声明模式不加密内容、打开无需密码，仅在支持权限的阅读器中限制操作，专业工具可绕过；水印已烧入页面像素，可阻止普通文本选择，但不能阻止 OCR、截图或图像编辑；ZIP 打包本身不加密，但包内每个 PDF 已按所选方式加密；生成后可在结果详情或 CSV 中核对 SHA-256 指纹。</p>
        </div>
      </div>
      <div class="form-grid name-grid">"""
add('security-ui',
    """        <small data-i18n="dpi.hint">越高越清晰，生成耗时和文件体积也越大</small>
      </label>
      <div class="form-grid name-grid">""",
    SEC_HTML)

# ============ 3. 静态 out.note（无 JS 降级） ============
add('out-note-static',
    '<p class="note" data-i18n="out.note">完全离线运行，文件不上传任何服务器；网页版不提供 PDF 权限密码，但水印烧进像素、文字不可选。</p>',
    '<p class="note" data-i18n="out.note">完全离线运行，文件不上传任何服务器；默认输出图片化水印 PDF（文字不可直接选择）。v1.16 起可选择 AES-256 打开密码或权限声明，并在结果详情/CSV 查看 SHA-256 指纹；权限位仅由阅读器自觉执行，ZIP 本身不加密。</p>')

# ============ 4. 详情弹窗两行 ============
add('detail-modal',
    """        <dt data-i18n="detail.pages">页面/图片数</dt><dd id="detailPages"></dd>
        <dt data-i18n="detail.error">错误或说明</dt><dd id="detailError" class="detail-error"></dd>""",
    """        <dt data-i18n="detail.pages">页面/图片数</dt><dd id="detailPages"></dd>
        <dt data-i18n="detail.encryption">加密状态</dt><dd id="detailEncryption"></dd>
        <dt data-i18n="detail.sha256">SHA-256 指纹</dt><dd id="detailSha256" class="detail-sha256"></dd>
        <dt data-i18n="detail.error">错误或说明</dt><dd id="detailError" class="detail-error"></dd>""")

# ============ 5. 中文 i18n ============
ZH_KEYS = """      'pdf.title': '{name} · {index}/{total}',
      'status.pdfViewerFail': 'PDF 预览打开失败，请改用下载或新窗口预览',
      'sec.security': 'PDF 加密与完整性',
      'security.modeLabel': '加密方式',
      'security.modeNone': '不加密（默认，兼容旧版）',
      'security.modeOpen': 'AES-256 打开密码（推荐）',
      'security.modePerm': '仅权限声明（无打开密码）',
      'security.modeHint': '打开密码是真正的内容加密；权限声明由阅读器自觉执行，可被绕过。密码仅在本次生成时使用，不会保存到本机。',
      'security.openPwLabel': '打开密码（至少 6 位）',
      'security.openPwConfirmLabel': '确认打开密码',
      'security.ownerPwLabel': '权限管理密码（所有者，至少 6 位）',
      'security.ownerPwConfirmLabel': '确认所有者密码',
      'security.permsLabel': '权限声明（阅读器自觉执行，可被绕过）',
      'security.permPrint': '允许打印',
      'security.permCopy': '允许复制内容',
      'security.permModify': '允许修改',
      'security.permAnnotate': '允许批注',
      'security.permForms': '允许填写表单',
      'security.permAssembly': '允许文档组装',
      'security.note': '说明：① 打开密码模式下，没有密码无法打开 PDF，也就无法直接编辑；② 权限声明模式不加密内容、打开无需密码，仅在支持权限的阅读器中限制操作，专业工具可绕过；③ 水印已烧入页面像素，可阻止普通文本选择，但不能阻止 OCR、截图或图像编辑；④ ZIP 打包本身不加密，但包内每个 PDF 已按所选方式加密；⑤ 生成后可在结果详情或 CSV 中核对 SHA-256 指纹，用于发现文件被篡改。',
      'security.errShort': '密码至少 6 个字符',
      'security.errBytes': '密码过长：AES-256 最多 127 个 UTF-8 字节',
      'security.errMismatch': '两次输入的密码不一致',
      'err.encryptLib': 'PDF 加密组件未加载，请刷新页面重试',
      'status.pdfEncryptedPreview': '该 PDF 已加密，请点「下载 PDF」后用支持 AES-256 的阅读器打开',
      'detail.encryption': '加密状态',
      'detail.sha256': 'SHA-256 指纹',
      'detail.encryptedAes': '已加密（AES-256 打开密码）',
      'detail.plain': '未加密（图片化水印）',
      'csv.encrypted': '已加密',
      'csv.plain': '未加密',
      'security.resetNote': 'PDF 加密密码不会被保存，恢复默认设置后需重新输入。'
    },"""
add('i18n-zh',
    """      'pdf.title': '{name} · {index}/{total}',
      'status.pdfViewerFail': 'PDF 预览打开失败，请改用下载或新窗口预览'
    },""",
    ZH_KEYS)

add('i18n-zh-outnote',
    "'out.note': '完全离线运行，文件不上传任何服务器；网页版不提供 PDF 权限密码，但水印烧进像素、文字不可选。',",
    "'out.note': '完全离线运行，文件不上传任何服务器；默认输出图片化水印 PDF（文字不可直接选择）。v1.16 起可选择 AES-256 打开密码或权限声明，并在结果详情/CSV 查看 SHA-256 指纹；权限位仅由阅读器自觉执行，ZIP 本身不加密。',")

add('i18n-zh-reset',
    "'settings.resetAllConfirm': '将清除本工具在本机保存的水印、命名、主题、筛选和运行历史，并刷新页面。已生成的 PDF 文件不会被删除。是否继续？',",
    "'settings.resetAllConfirm': '将清除本工具在本机保存的水印、命名、主题、筛选和运行历史，并刷新页面。已生成的 PDF 文件不会被删除；PDF 加密密码不会被保存，需重新输入。是否继续？',")

# ============ 6. 英文 i18n ============
EN_KEYS = """      'pdf.title': '{name} · {index}/{total}',
      'status.pdfViewerFail': 'Could not open the PDF preview; use download or open in a new window instead',
      'sec.security': 'PDF Encryption & Integrity',
      'security.modeLabel': 'Encryption',
      'security.modeNone': 'None (default, backward compatible)',
      'security.modeOpen': 'AES-256 open password (recommended)',
      'security.modePerm': 'Permissions only (no open password)',
      'security.modeHint': 'An open password truly encrypts the content; permission flags are advisory and can be bypassed. Passwords are used only for this run and are never stored.',
      'security.openPwLabel': 'Open password (at least 6 characters)',
      'security.openPwConfirmLabel': 'Confirm open password',
      'security.ownerPwLabel': 'Owner/permissions password (at least 6 characters)',
      'security.ownerPwConfirmLabel': 'Confirm owner password',
      'security.permsLabel': 'Permission flags (advisory; readers may bypass them)',
      'security.permPrint': 'Allow printing',
      'security.permCopy': 'Allow copying content',
      'security.permModify': 'Allow modifying',
      'security.permAnnotate': 'Allow annotating',
      'security.permForms': 'Allow filling forms',
      'security.permAssembly': 'Allow document assembly',
      'security.note': 'Notes: (1) Open-password mode encrypts the PDF; without the password it cannot be opened or edited. (2) Permissions-only mode does not encrypt content and opens without a password; it only restricts actions in conforming readers and can be bypassed by dedicated tools. (3) The watermark is burned into page pixels and blocks ordinary text selection, but not OCR, screenshots or image editing. (4) The ZIP itself is not encrypted, but every PDF inside is encrypted as selected. (5) After generation, verify the SHA-256 fingerprint in result details or CSV to detect tampering.',
      'security.errShort': 'Password must be at least 6 characters',
      'security.errBytes': 'Password too long: AES-256 allows at most 127 UTF-8 bytes',
      'security.errMismatch': 'The two passwords do not match',
      'err.encryptLib': 'PDF encryption component failed to load; refresh the page and try again',
      'status.pdfEncryptedPreview': 'This PDF is encrypted. Use "Download PDF" and open it in an AES-256-capable reader.',
      'detail.encryption': 'Encryption',
      'detail.sha256': 'SHA-256 fingerprint',
      'detail.encryptedAes': 'Encrypted (AES-256 open password)',
      'detail.plain': 'Not encrypted (image-based watermark)',
      'csv.encrypted': 'Encrypted',
      'csv.plain': 'Plain',
      'security.resetNote': 'PDF passwords are never stored; you will need to re-enter them after resetting defaults.'
    }"""
add('i18n-en',
    """      'pdf.title': '{name} · {index}/{total}',
      'status.pdfViewerFail': 'Could not open the PDF preview; use download or open in a new window instead'
    }""",
    EN_KEYS)

add('i18n-en-outnote',
    "'out.note': 'Runs fully offline; files are never uploaded. The web version has no PDF permission password, but the watermark is burned into pixels and text is not selectable.',",
    "'out.note': 'Runs fully offline; files are never uploaded. By default the output is an image-based watermarked PDF (text is not directly selectable). Since v1.16 you can optionally enable an AES-256 open password or permission flags, and inspect the SHA-256 fingerprint in details/CSV. Permission flags are advisory, and the ZIP itself is not encrypted.',")

add('i18n-en-reset',
    "'settings.resetAllConfirm': 'This removes watermark, naming, theme, filter and run-history preferences saved by this tool, then reloads the page. Generated PDF files are not deleted. Continue?',",
    "'settings.resetAllConfirm': 'This removes watermark, naming, theme, filter and run-history preferences saved by this tool, then reloads the page. Generated PDF files are not deleted. PDF passwords are never stored and must be re-entered. Continue?',")

# ============ 7. 应用 JS：el / errEls ============
add('el-refs',
    """    pdfViewerCanvas: document.getElementById('pdfViewerCanvas'),
    pdfViewerCanvasWrap: document.getElementById('pdfViewerCanvasWrap')
  };""",
    """    pdfViewerCanvas: document.getElementById('pdfViewerCanvas'),
    pdfViewerCanvasWrap: document.getElementById('pdfViewerCanvasWrap'),
    pdfSecurityMode: document.getElementById('pdfSecurityMode'),
    pdfOpenPassword: document.getElementById('pdfOpenPassword'),
    pdfOpenPasswordConfirm: document.getElementById('pdfOpenPasswordConfirm'),
    pdfOwnerPassword: document.getElementById('pdfOwnerPassword'),
    pdfOwnerPasswordConfirm: document.getElementById('pdfOwnerPasswordConfirm'),
    openPwField: document.getElementById('openPwField'),
    openPwConfirmField: document.getElementById('openPwConfirmField'),
    ownerPwField: document.getElementById('ownerPwField'),
    ownerPwConfirmField: document.getElementById('ownerPwConfirmField'),
    permOptionsField: document.getElementById('permOptionsField'),
    permAllowPrinting: document.getElementById('permAllowPrinting'),
    permAllowCopying: document.getElementById('permAllowCopying'),
    permAllowModifying: document.getElementById('permAllowModifying'),
    permAllowAnnotating: document.getElementById('permAllowAnnotating'),
    permAllowForms: document.getElementById('permAllowForms'),
    permAllowAssembly: document.getElementById('permAllowAssembly'),
    detailEncryption: document.getElementById('detailEncryption'),
    detailSha256: document.getElementById('detailSha256')
  };""")

add('err-els',
    """    pdfNameTemplate: document.getElementById('err-pdfNameTemplate'),
    zipNameTemplate: document.getElementById('err-zipNameTemplate')
  };""",
    """    pdfNameTemplate: document.getElementById('err-pdfNameTemplate'),
    zipNameTemplate: document.getElementById('err-zipNameTemplate'),
    pdfOpenPassword: document.getElementById('err-pdfOpenPassword'),
    pdfOpenPasswordConfirm: document.getElementById('err-pdfOpenPasswordConfirm'),
    pdfOwnerPassword: document.getElementById('err-pdfOwnerPassword'),
    pdfOwnerPasswordConfirm: document.getElementById('err-pdfOwnerPasswordConfirm')
  };""")

# ============ 8. readOpts ============
add('read-opts',
    """      dpi: parseInt(el.dpi.value, 10) || 200
    };""",
    """      dpi: parseInt(el.dpi.value, 10) || 200,
      security: collectSecuritySettings()
    };""")

# ============ 9. 安全函数块 ============
SEC_FUNCS = r'''  // ------------------------------------------------------------------
  // v1.16.0 PDF 加密与完整性指纹（纯本地；密码仅在当次内存中，不持久化）
  // ------------------------------------------------------------------
  function collectSecuritySettings() {
    var mode = el.pdfSecurityMode ? el.pdfSecurityMode.value : 'none';
    if (mode !== 'open-password' && mode !== 'permissions') mode = 'none';
    var settings = { mode: mode, openPassword: '', ownerPassword: '', permissions: null };
    if (mode === 'open-password') {
      settings.openPassword = el.pdfOpenPassword ? el.pdfOpenPassword.value : '';
    } else if (mode === 'permissions') {
      settings.ownerPassword = el.pdfOwnerPassword ? el.pdfOwnerPassword.value : '';
      var allowPrinting = !!(el.permAllowPrinting && el.permAllowPrinting.checked);
      var allowCopying = !!(el.permAllowCopying && el.permAllowCopying.checked);
      settings.permissions = {
        allowPrinting: allowPrinting,
        allowModifying: !!(el.permAllowModifying && el.permAllowModifying.checked),
        allowCopying: allowCopying,
        allowAnnotating: !!(el.permAllowAnnotating && el.permAllowAnnotating.checked),
        allowFillingForms: !!(el.permAllowForms && el.permAllowForms.checked),
        allowExtraction: allowCopying,
        allowAssembly: !!(el.permAllowAssembly && el.permAllowAssembly.checked),
        allowHighQualityPrint: allowPrinting
      };
    }
    return settings;
  }

  function utf8ByteLength(value) {
    try { return new TextEncoder().encode(String(value || '')).length; }
    catch (e) { return String(value || '').length; }
  }

  function validateSecuritySettings() {
    var errors = {};
    if (!el.pdfSecurityMode) return errors;
    var mode = el.pdfSecurityMode.value;
    if (mode === 'open-password') {
      var pw = el.pdfOpenPassword ? el.pdfOpenPassword.value : '';
      var pw2 = el.pdfOpenPasswordConfirm ? el.pdfOpenPasswordConfirm.value : '';
      if (pw.length < 6) errors.pdfOpenPassword = tr('security.errShort');
      else if (utf8ByteLength(pw) > 127) errors.pdfOpenPassword = tr('security.errBytes');
      else if (pw !== pw2) errors.pdfOpenPasswordConfirm = tr('security.errMismatch');
    } else if (mode === 'permissions') {
      var ow = el.pdfOwnerPassword ? el.pdfOwnerPassword.value : '';
      var ow2 = el.pdfOwnerPasswordConfirm ? el.pdfOwnerPasswordConfirm.value : '';
      if (ow.length < 6) errors.pdfOwnerPassword = tr('security.errShort');
      else if (utf8ByteLength(ow) > 127) errors.pdfOwnerPassword = tr('security.errBytes');
      else if (ow !== ow2) errors.pdfOwnerPasswordConfirm = tr('security.errMismatch');
    }
    return errors;
  }

  function updateSecurityFields() {
    if (!el.pdfSecurityMode) return;
    var mode = el.pdfSecurityMode.value;
    var open = mode === 'open-password';
    var perm = mode === 'permissions';
    if (el.openPwField) el.openPwField.hidden = !open;
    if (el.openPwConfirmField) el.openPwConfirmField.hidden = !open;
    if (el.ownerPwField) el.ownerPwField.hidden = !perm;
    if (el.ownerPwConfirmField) el.ownerPwConfirmField.hidden = !perm;
    if (el.permOptionsField) el.permOptionsField.hidden = !perm;
  }

  function initSecurityFields() {
    updateSecurityFields();
    if (el.pdfSecurityMode) {
      el.pdfSecurityMode.addEventListener('change', function () {
        updateSecurityFields();
        validate();
        updateRunState();
        updateSteps();
      });
    }
    ['pdfOpenPassword', 'pdfOpenPasswordConfirm', 'pdfOwnerPassword', 'pdfOwnerPasswordConfirm']
      .forEach(function (id) {
        if (!el[id]) return;
        el[id].addEventListener('input', function () {
          validate();
          updateRunState();
          updateSteps();
        });
      });
    ['permAllowPrinting', 'permAllowCopying', 'permAllowModifying', 'permAllowAnnotating', 'permAllowForms', 'permAllowAssembly']
      .forEach(function (id) {
        if (!el[id]) return;
        el[id].addEventListener('change', function () {
          validate();
          updateRunState();
          updateSteps();
        });
      });
  }

  async function sha256Hex(bytes) {
    if (!window.crypto || !crypto.subtle) throw new Error(tr('err.encryptLib'));
    var digest = await crypto.subtle.digest('SHA-256', bytes);
    var view = new Uint8Array(digest);
    var hex = '';
    for (var i = 0; i < view.length; i++) hex += ('0' + view[i].toString(16)).slice(-2);
    return hex;
  }

  async function applyPdfEncryption(bytes, security) {
    if (!window.PDFEncrypt || typeof window.PDFEncrypt.encryptPDF !== 'function') {
      throw new Error(tr('err.encryptLib'));
    }
    if (security.mode === 'open-password') {
      return await window.PDFEncrypt.encryptPDF(bytes, security.openPassword, { algorithm: 'AES-256' });
    }
    if (security.mode === 'permissions') {
      var p = security.permissions || {};
      return await window.PDFEncrypt.encryptPDF(bytes, '', {
        ownerPassword: security.ownerPassword,
        algorithm: 'AES-256',
        allowPrinting: !!p.allowPrinting,
        allowModifying: !!p.allowModifying,
        allowCopying: !!p.allowCopying,
        allowAnnotating: !!p.allowAnnotating,
        allowFillingForms: !!p.allowFillingForms,
        allowExtraction: !!p.allowExtraction,
        allowAssembly: !!p.allowAssembly,
        allowHighQualityPrint: !!p.allowHighQualityPrint
      });
    }
    return bytes;
  }

  // ------------------------------------------------------------------
  // 水印预设与参数记忆
  // ------------------------------------------------------------------
  var WM_SETTINGS_KEY = 'wb-image-pdf-wm-settings-v1';'''
add('security-funcs',
    """  // ------------------------------------------------------------------
  // 水印预设与参数记忆
  // ------------------------------------------------------------------
  var WM_SETTINGS_KEY = 'wb-image-pdf-wm-settings-v1';""",
    SEC_FUNCS)

# ============ 10. validate 接入（必须在 errEls DOM 同步之前合并） ============
add('validate-security-merge',
    """    if (!normalizeColor(el.wmColor.value)) errors.color = tr('err.color');

    for (var key in errEls) {""",
    """    if (!normalizeColor(el.wmColor.value)) errors.color = tr('err.color');

    var securityErrors = validateSecuritySettings();
    Object.keys(securityErrors).forEach(function (key) { errors[key] = securityErrors[key]; });

    for (var key in errEls) {""")

# ============ 11. CSV ============
add('csv-header',
    """      '序号', '原始相对路径', '输出路径', '状态', '输出字节数', '耗时毫秒', '错误信息',
      '源文件大小字节', '输出页数或图片数', '生成时间'""",
    """      '序号', '原始相对路径', '输出路径', '状态', '输出字节数', '耗时毫秒', '错误信息',
      '源文件大小字节', '输出页数或图片数', '生成时间', '加密状态', '加密算法', 'SHA-256指纹'""")

add('csv-row',
    """        item.sourceSize || 0,
        item.ok && item.pages ? item.pages.length : 0,
        item.createdAt || ''
      ]);""",
    """        item.sourceSize || 0,
        item.ok && item.pages ? item.pages.length : 0,
        item.createdAt || '',
        item.ok ? (item.encrypted ? '已加密(AES-256)' : '未加密') : '',
        item.ok && item.encryptionAlgorithm ? item.encryptionAlgorithm : '',
        item.ok && item.sha256 ? item.sha256 : ''
      ]);""")

# ============ 12. 详情填充 ============
add('detail-populate',
    """    el.detailOutputBytes.textContent = item.bytes && item.bytes.length ? formatSize(item.bytes.length) : tr('detail.none');
    el.detailPages.textContent = item.pages && item.pages.length ? String(item.pages.length) : tr('detail.none');
    el.detailError.textContent = item.error || tr('detail.none');""",
    """    el.detailOutputBytes.textContent = item.bytes && item.bytes.length ? formatSize(item.bytes.length) : tr('detail.none');
    el.detailPages.textContent = item.pages && item.pages.length ? String(item.pages.length) : tr('detail.none');
    if (el.detailEncryption) {
      el.detailEncryption.textContent = item.encrypted ? tr('detail.encryptedAes') : tr('detail.plain');
    }
    if (el.detailSha256) {
      el.detailSha256.textContent = item.sha256 ? item.sha256 : tr('detail.none');
    }
    el.detailError.textContent = item.error || tr('detail.none');""")

# ============ 13. 应用内预览拦截 ============
add('viewer-block',
    """    if (!item || !item.bytes || !item.bytes.length) {
      setStatus('status.pdfViewerFail', null, 'error');
      return;
    }
    state.pdfViewerTrigger = trigger || null;""",
    """    if (!item || !item.bytes || !item.bytes.length) {
      setStatus('status.pdfViewerFail', null, 'error');
      return;
    }
    if (item.encrypted) {
      setStatus('status.pdfEncryptedPreview', null, 'warn');
      return;
    }
    state.pdfViewerTrigger = trigger || null;""")

# ============ 14. 结果行预览按钮：加密项不渲染 ============
add('result-buttons',
    """        // 兜底：下载属性被忽略时，新窗口打开 PDF 供手动另存 / 分享
        var open = document.createElement('button');
        open.type = 'button';
        open.className = 'btn btn-text btn-small js-open-pdf';
        open.textContent = tr('btn.preview');
        open.title = tr('title.preview');
        open.addEventListener('click', function () {
          if (!window.OfflineDL.openPreview(item.bytes, item.name, 'application/pdf')) {
            setStatus('status.previewOpenFail', null, 'warn');
          }
        });
        row.appendChild(open);

        var inAppPdf = document.createElement('button');
        inAppPdf.type = 'button';
        inAppPdf.className = 'btn btn-text btn-small js-view-pdf';
        inAppPdf.textContent = tr('btn.viewPdf');
        inAppPdf.title = tr('title.viewPdf');
        inAppPdf.setAttribute('data-uid', item.uid);
        row.appendChild(inAppPdf);""",
    """        // 加密 PDF 无法在应用内/新窗口预览器中无密码打开，仅保留下载入口
        if (!item.encrypted) {
          // 兜底：下载属性被忽略时，新窗口打开 PDF 供手动另存 / 分享
          var open = document.createElement('button');
          open.type = 'button';
          open.className = 'btn btn-text btn-small js-open-pdf';
          open.textContent = tr('btn.preview');
          open.title = tr('title.preview');
          open.addEventListener('click', function () {
            if (!window.OfflineDL.openPreview(item.bytes, item.name, 'application/pdf')) {
              setStatus('status.previewOpenFail', null, 'warn');
            }
          });
          row.appendChild(open);

          var inAppPdf = document.createElement('button');
          inAppPdf.type = 'button';
          inAppPdf.className = 'btn btn-text btn-small js-view-pdf';
          inAppPdf.textContent = tr('btn.viewPdf');
          inAppPdf.title = tr('title.viewPdf');
          inAppPdf.setAttribute('data-uid', item.uid);
          row.appendChild(inAppPdf);
        }""")

# ============ 15. ZIP manifest ============
add('manifest-top',
    """        entryCount: sourceItems.length,
        entries: sourceItems.map(function (entry) {""",
    """        entryCount: sourceItems.length,
        zipEncryption: false,
        pdfEncryption: 'per-file AES-256 when enabled; otherwise none',
        entries: sourceItems.map(function (entry) {""")

add('manifest-entry',
    """            createdAt: item.createdAt || '',
            durationMs: item.durationMs || 0
          };""",
    """            createdAt: item.createdAt || '',
            durationMs: item.durationMs || 0,
            encrypted: !!item.encrypted,
            encryptionMode: item.encryptionMode || 'none',
            encryptionAlgorithm: item.encryptionAlgorithm || '',
            sha256: item.sha256 || ''
          };""")

# ============ 16. processFileItem 加密 + 指纹 ============
add('process-encrypt',
    """      setStage(2);
      var output = await window.Converter.canvasesToPdf(canvases);
      var bytes = await outputToBytes(output);
      if (!bytes || !bytes.length) throw new Error(tr('err.pdfEmpty'));
      if (bytes[0] !== 0x25 || bytes[1] !== 0x50) throw new Error(tr('err.pdfFormat'));

      var blobUrl = window.OfflineDL.bytesToBlobUrl(bytes, 'application/pdf');""",
    """      setStage(2);
      var output = await window.Converter.canvasesToPdf(canvases);
      var bytes = await outputToBytes(output);
      if (!bytes || !bytes.length) throw new Error(tr('err.pdfEmpty'));
      if (bytes[0] !== 0x25 || bytes[1] !== 0x50) throw new Error(tr('err.pdfFormat'));

      var security = (opts && opts.security) || collectSecuritySettings();
      var finalBytes = bytes;
      var encryptionMode = 'none';
      var encryptionAlgorithm = '';
      var encryptionPermissions = null;
      if (security.mode !== 'none') {
        // 加密失败会直接抛错进入失败分支，绝不回退输出未加密文件冒充成功
        finalBytes = await applyPdfEncryption(bytes, security);
        encryptionMode = security.mode;
        encryptionAlgorithm = 'AES-256';
        encryptionPermissions = security.mode === 'permissions' ? security.permissions : null;
      }
      var sha256Value = '';
      try { sha256Value = await sha256Hex(finalBytes); } catch (shaErr) { sha256Value = ''; }

      var blobUrl = window.OfflineDL.bytesToBlobUrl(finalBytes, 'application/pdf');""")

add('process-return',
    """        createdAt: new Date().toISOString(),
        durationMs: Date.now() - itemStartedAt,
        ok: true
      };""",
    """        createdAt: new Date().toISOString(),
        durationMs: Date.now() - itemStartedAt,
        sha256: sha256Value,
        encrypted: encryptionMode !== 'none',
        encryptionMode: encryptionMode,
        encryptionAlgorithm: encryptionAlgorithm,
        encryptionPermissions: encryptionPermissions,
        ok: true
      };""")

# ============ 17. 启动初始化 ============
add('init-security',
    """  setStatus('status.ready');
  bindEvents();
  customWmPresets = loadCustomWmPresets();""",
    """  setStatus('status.ready');
  bindEvents();
  initSecurityFields();
  customWmPresets = loadCustomWmPresets();""")

# ============ 18. 版本号 ============
add('version-element',
    '<span id="appVersion" class="app-version">v1.15.0</span>',
    '<span id="appVersion" class="app-version">v1.16.0</span>')
add('version-fallback-or',
    "|| 'v1.15.0'",
    "|| 'v1.16.0'",
    count=1)
add('version-fallback-colon',
    ": 'v1.15.0'",
    ": 'v1.16.0'",
    count=2)

# ============ 应用替换 ============
for name, old, new, count in REPLACEMENTS:
    actual = html.count(old)
    if actual != count:
        print(f'[FAIL] {name}: expected {count}, found {actual}')
        sys.exit(1)
    html = html.replace(old, new)
    print(f'[ok] {name}')

# ============ 19. 内联加密库 UMD ============
umd = UMD.read_text(encoding='utf-8')
umd = umd.replace('</script>', '<\\/script>')
pattern = re.compile(r'(<!-- vendor/pdf-lib\.min\.js -->.*?</script>)', re.S)
matches = pattern.findall(html)
if len(matches) != 1:
    print(f'[FAIL] umd-anchor: expected 1, found {len(matches)}')
    sys.exit(1)
html = pattern.sub(lambda m: m.group(1) + '\n<script>\n' + umd + '\n</script>', html, count=1)
print('[ok] umd-inline')

TARGET.write_text(html, encoding='utf-8')
sha = hashlib.sha256(TARGET.read_bytes()).hexdigest()
print(f'original_len={original_len} new_len={len(html)}')
print(f'sha256={sha}')
print('backup=', BACKUP)
