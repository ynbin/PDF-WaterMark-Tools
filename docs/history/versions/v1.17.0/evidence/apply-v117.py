#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.17.0 断言式补丁：在 v1.16.0 工作主文件上新增「每文件随机密码」加密模式。

设计要点：
- 每文件 16-18 位 crypto 安全随机密码（大小写+数字+英文符号，四类齐全）。
- 密码只存模块级内存 Map randomPwStore[uid]，不进入 result 对象，
  因而天然不进 localStorage / 结果 CSV / ZIP manifest / run-log / 历史。
- 详情弹窗默认掩码、可显示/复制；用户主动点击导出 UTF-8 BOM 密码清单 CSV。
- 复用 v1.16 的 AES-256、SHA-256、加密失败不回退、预览拦截。
"""
import hashlib
import shutil
import sys
from pathlib import Path

PROJECT = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版')
TARGET = PROJECT / 'pdf-watermark-tool.html'
BACKUP = Path('/tmp/v117-build/before-v117.html')

shutil.copy2(TARGET, BACKUP)
html = TARGET.read_text(encoding='utf-8')
original_len = len(html)

REPLACEMENTS = []


def add(name, old, new, count=1):
    REPLACEMENTS.append((name, old, new, count))


# ============ A. CSS ============
add('css',
    """.result-enc-badge{display:inline-block;margin-left:6px;padding:1px 7px;border-radius:10px;font-size:11px;background:rgba(120,120,120,.16);white-space:nowrap;}
</style>""",
    """.result-enc-badge{display:inline-block;margin-left:6px;padding:1px 7px;border-radius:10px;font-size:11px;background:rgba(120,120,120,.16);white-space:nowrap;}
/* ===== v1.17.0 每文件随机密码 ===== */
.random-pw-hint{margin:2px 0 0;line-height:1.6;}
.random-pw-warn{margin:6px 0 0;padding:8px 10px;border-radius:8px;background:rgba(214,158,46,.12);border:1px solid rgba(214,158,46,.35);font-size:12.5px;line-height:1.6;}
.detail-random-pw{display:flex;flex-wrap:wrap;align-items:center;gap:8px;}
.detail-random-pw .detail-sha256{flex:1 1 220px;min-width:180px;letter-spacing:.5px;}
#exportRandomPwBtn[hidden],#detailRandomPw[hidden],#detailRandomPwLabel[hidden]{display:none !important;}
</style>""")

# ============ B. 安全卡片新增 random 选项 ============
add('security-option',
    """              <option value="permissions" data-i18n="security.modePerm">仅权限声明（无打开密码）</option>
            </select>""",
    """              <option value="permissions" data-i18n="security.modePerm">仅权限声明（无打开密码）</option>
              <option value="random" data-i18n="security.modeRandom">每文件随机密码（16-18 位，仅本次显示）</option>
            </select>""")

# ============ C. random 说明/警示区（插在 security.note 前） ============
add('random-field-ui',
    """          <p class="note security-note" data-i18n="security.note">说明：打开密码模式下没有密码无法打开 PDF；权限声明模式不加密内容、打开无需密码，仅在支持权限的阅读器中限制操作，专业工具可绕过；水印已烧入页面像素，可阻止普通文本选择，但不能阻止 OCR、截图或图像编辑；ZIP 打包本身不加密，但包内每个 PDF 已按所选方式加密；生成后可在结果详情或 CSV 中核对 SHA-256 指纹。</p>""",
    """          <div class="field field-wide" id="randomPwField" hidden>
            <span data-i18n="security.randomLabel">每文件随机打开密码（AES-256）</span>
            <p class="note random-pw-hint" data-i18n="security.randomHint">将为每个 PDF 单独生成一个 16-18 位随机密码（含大写、小写、数字与英文符号）。密码只在本次生成后于结果详情中显示一次，并可主动导出密码清单；工具不会写入本机存储、结果 CSV、ZIP 清单或运行日志，关闭页面后无法找回。请在生成后立即导出并妥善保管，否则加密 PDF 将无法打开。</p>
            <p class="random-pw-warn" data-i18n="security.randomWarn">注意：随机密码不记录、不可找回；不导出清单就关闭页面，对应 PDF 将永久无法打开。ZIP 容器本身不加密，包内每个 PDF 已独立加密。</p>
          </div>
          <p class="note security-note" data-i18n="security.note">说明：打开密码模式下没有密码无法打开 PDF；权限声明模式不加密内容、打开无需密码，仅在支持权限的阅读器中限制操作，专业工具可绕过；水印已烧入页面像素，可阻止普通文本选择，但不能阻止 OCR、截图或图像编辑；ZIP 打包本身不加密，但包内每个 PDF 已按所选方式加密；生成后可在结果详情或 CSV 中核对 SHA-256 指纹。</p>""")

# ============ D. 结果工具栏导出清单按钮 ============
add('toolbar-export-btn',
    """        <a id="exportCsvBtn" class="btn btn-secondary btn-small is-disabled" role="button" aria-disabled="true" download data-i18n="btn.exportCsv">导出结果 CSV</a>
        <span id="resultStats" class="result-stats"></span>""",
    """        <a id="exportCsvBtn" class="btn btn-secondary btn-small is-disabled" role="button" aria-disabled="true" download data-i18n="btn.exportCsv">导出结果 CSV</a>
        <a id="exportRandomPwBtn" class="btn btn-secondary btn-small is-disabled" role="button" aria-disabled="true" download hidden data-i18n="security.exportList">导出随机密码清单</a>
        <span id="resultStats" class="result-stats"></span>""")

# ============ E. 详情弹窗随机密码行 ============
add('detail-modal-row',
    """        <dt data-i18n="detail.sha256">SHA-256 指纹</dt><dd id="detailSha256" class="detail-sha256"></dd>
        <dt data-i18n="detail.error">错误或说明</dt><dd id="detailError" class="detail-error"></dd>""",
    """        <dt data-i18n="detail.sha256">SHA-256 指纹</dt><dd id="detailSha256" class="detail-sha256"></dd>
        <dt id="detailRandomPwLabel" data-i18n="detail.randomPassword" hidden>随机打开密码（仅本次显示）</dt>
        <dd id="detailRandomPw" class="detail-random-pw" hidden>
          <span id="detailRandomPwText" class="detail-sha256"></span>
          <button type="button" id="detailRandomPwToggle" class="btn btn-text btn-small" data-i18n="security.showPw">显示</button>
          <button type="button" id="detailRandomPwCopy" class="btn btn-text btn-small" data-i18n="security.copyPw">复制</button>
        </dd>
        <dt data-i18n="detail.error">错误或说明</dt><dd id="detailError" class="detail-error"></dd>""")

# ============ F. 中文 i18n ============
add('i18n-zh',
    """      'security.resetNote': 'PDF 加密密码不会被保存，恢复默认设置后需重新输入。'""",
    """      'security.resetNote': 'PDF 加密密码不会被保存，恢复默认设置后需重新输入。',
      'security.modeRandom': '每文件随机密码（16-18 位，仅本次显示）',
      'security.randomLabel': '每文件随机打开密码（AES-256）',
      'security.randomHint': '将为每个 PDF 单独生成一个 16-18 位随机密码（含大写、小写、数字与英文符号）。密码只在本次生成后于结果详情中显示一次，并可主动导出密码清单；工具不会写入本机存储、结果 CSV、ZIP 清单或运行日志，关闭页面后无法找回。请在生成后立即导出并妥善保管，否则加密 PDF 将无法打开。',
      'security.randomWarn': '注意：随机密码不记录、不可找回；不导出清单就关闭页面，对应 PDF 将永久无法打开。ZIP 容器本身不加密，包内每个 PDF 已独立加密。',
      'security.exportList': '导出随机密码清单',
      'security.showPw': '显示',
      'security.hidePw': '隐藏',
      'security.copyPw': '复制',
      'security.copied': '已复制到剪贴板',
      'security.copyFail': '复制失败，请手动选择密码文本复制',
      'security.randomListEmpty': '当前没有可导出的随机密码（仅随机密码模式生成的成功项会列入）',
      'security.randomListExported': '已导出 {n} 个随机密码，请立即妥善保存；工具不会再次显示或找回',
      'detail.randomPassword': '随机打开密码（仅本次显示）'""")

# ============ G. 英文 i18n ============
add('i18n-en',
    """      'security.resetNote': 'PDF passwords are never stored; you will need to re-enter them after resetting defaults.'""",
    """      'security.resetNote': 'PDF passwords are never stored; you will need to re-enter them after resetting defaults.',
      'security.modeRandom': 'Per-file random password (16-18 chars, shown once)',
      'security.randomLabel': 'Per-file random open password (AES-256)',
      'security.randomHint': 'A separate 16-18 character random password (upper/lower case, digits and English symbols) is generated for each PDF. It is shown only once in the result details and can be exported as a password list on demand. The tool never writes it to local storage, the result CSV, the ZIP manifest or run logs; it cannot be recovered after the page closes. Export and store it immediately, otherwise the encrypted PDF cannot be opened.',
      'security.randomWarn': 'Warning: random passwords are not recorded and cannot be recovered. Closing the page without exporting the list makes the PDFs permanently unopenable. The ZIP container itself is not encrypted; each PDF inside is encrypted independently.',
      'security.exportList': 'Export random password list',
      'security.showPw': 'Show',
      'security.hidePw': 'Hide',
      'security.copyPw': 'Copy',
      'security.copied': 'Copied to clipboard',
      'security.copyFail': 'Copy failed; please select and copy the password text manually',
      'security.randomListEmpty': 'No random passwords to export (only successful random-mode items are listed)',
      'security.randomListExported': 'Exported {n} random passwords. Save them now; the tool cannot show or recover them again.',
      'detail.randomPassword': 'Random open password (shown this session only)'""")

# ============ H. el refs ============
add('el-refs',
    """    detailEncryption: document.getElementById('detailEncryption'),
    detailSha256: document.getElementById('detailSha256')
  };""",
    """    detailEncryption: document.getElementById('detailEncryption'),
    detailSha256: document.getElementById('detailSha256'),
    randomPwField: document.getElementById('randomPwField'),
    exportRandomPwBtn: document.getElementById('exportRandomPwBtn'),
    detailRandomPwLabel: document.getElementById('detailRandomPwLabel'),
    detailRandomPw: document.getElementById('detailRandomPw'),
    detailRandomPwText: document.getElementById('detailRandomPwText'),
    detailRandomPwToggle: document.getElementById('detailRandomPwToggle'),
    detailRandomPwCopy: document.getElementById('detailRandomPwCopy')
  };""")

# ============ I. collectSecuritySettings 白名单 ============
add('collect-mode',
    """    var mode = el.pdfSecurityMode ? el.pdfSecurityMode.value : 'none';
    if (mode !== 'open-password' && mode !== 'permissions') mode = 'none';
    var settings = { mode: mode, openPassword: '', ownerPassword: '', permissions: null };
    if (mode === 'open-password') {""",
    """    var mode = el.pdfSecurityMode ? el.pdfSecurityMode.value : 'none';
    if (mode !== 'open-password' && mode !== 'permissions' && mode !== 'random') mode = 'none';
    var settings = { mode: mode, openPassword: '', ownerPassword: '', permissions: null, randomPassword: '' };
    if (mode === 'open-password') {""")

# ============ J. updateSecurityFields random 显隐 ============
add('update-fields',
    """    var open = mode === 'open-password';
    var perm = mode === 'permissions';
    if (el.openPwField) el.openPwField.hidden = !open;
    if (el.openPwConfirmField) el.openPwConfirmField.hidden = !open;
    if (el.ownerPwField) el.ownerPwField.hidden = !perm;
    if (el.ownerPwConfirmField) el.ownerPwConfirmField.hidden = !perm;
    if (el.permOptionsField) el.permOptionsField.hidden = !perm;""",
    """    var open = mode === 'open-password';
    var perm = mode === 'permissions';
    var random = mode === 'random';
    if (el.openPwField) el.openPwField.hidden = !open;
    if (el.openPwConfirmField) el.openPwConfirmField.hidden = !open;
    if (el.ownerPwField) el.ownerPwField.hidden = !perm;
    if (el.ownerPwConfirmField) el.ownerPwConfirmField.hidden = !perm;
    if (el.permOptionsField) el.permOptionsField.hidden = !perm;
    if (el.randomPwField) el.randomPwField.hidden = !random;""")

# ============ K. applyPdfEncryption random 分支 ============
add('apply-random-branch',
    """    if (security.mode === 'open-password') {
      return await window.PDFEncrypt.encryptPDF(bytes, security.openPassword, { algorithm: 'AES-256' });
    }
    if (security.mode === 'permissions') {""",
    """    if (security.mode === 'open-password') {
      return await window.PDFEncrypt.encryptPDF(bytes, security.openPassword, { algorithm: 'AES-256' });
    }
    if (security.mode === 'random') {
      if (!security.randomPassword) throw new Error(tr('err.encryptLib'));
      return await window.PDFEncrypt.encryptPDF(bytes, security.randomPassword, { algorithm: 'AES-256' });
    }
    if (security.mode === 'permissions') {""")

# ============ L. 随机密码函数块 ============
RANDOM_FUNCS = r'''    return bytes;
  }

  // ------------------------------------------------------------------
  // v1.17.0 每文件随机密码（crypto 安全随机；仅存于当次内存 Map，不持久化）
  // ------------------------------------------------------------------
  var randomPwStore = {};
  var detailRandomPwShown = false;

  function secureRandomInt(max) {
    var limit = Math.floor(0x100000000 / max) * max;
    var buf = new Uint32Array(1);
    do { crypto.getRandomValues(buf); } while (buf[0] >= limit);
    return buf[0] % max;
  }

  function generateRandomPassword() {
    var upper = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
    var lower = 'abcdefghijklmnopqrstuvwxyz';
    var digits = '0123456789';
    var symbols = '!@#$%^&*-_=+?';
    var all = upper + lower + digits + symbols;
    var len = 16 + secureRandomInt(3); // 16 / 17 / 18
    var chars = [
      upper.charAt(secureRandomInt(upper.length)),
      lower.charAt(secureRandomInt(lower.length)),
      digits.charAt(secureRandomInt(digits.length)),
      symbols.charAt(secureRandomInt(symbols.length))
    ];
    for (var i = 4; i < len; i++) chars.push(all.charAt(secureRandomInt(all.length)));
    for (var j = len - 1; j > 0; j--) {
      var k = secureRandomInt(j + 1);
      var tmp = chars[j]; chars[j] = chars[k]; chars[k] = tmp;
    }
    return chars.join('');
  }

  function buildRandomPasswordCsv() {
    var rows = [['序号', '原始文件名', '输出文件名', '打开密码', 'SHA-256指纹', '生成时间']];
    var n = 0;
    state.results.forEach(function (item) {
      var pw = item.ok && item.encryptionMode === 'random' ? randomPwStore[item.uid] : '';
      if (!pw) return;
      n++;
      rows.push([n, item.sourceName || item.name || '', item.name || '', pw, item.sha256 || '', item.createdAt || '']);
    });
    return { csv: '\uFEFF' + rows.map(function (row) { return row.map(csvEscape).join(','); }).join('\r\n'), count: n };
  }

  function updateRandomPwLink() {
    if (!el.exportRandomPwBtn) return;
    var built = buildRandomPasswordCsv();
    var n = built.count;
    el.exportRandomPwBtn.hidden = n === 0;
    if (n > 0 && !state.running) {
      try {
        var bytes = new TextEncoder().encode(built.csv);
        if (state.randomPwUrl) URL.revokeObjectURL(state.randomPwUrl);
        state.randomPwUrl = window.OfflineDL.bytesToBlobUrl(bytes, 'text/csv;charset=utf-8');
        var filename = 'random-passwords_' + stamp() + '.csv';
        setLinkEnabled(el.exportRandomPwBtn, !!state.randomPwUrl, state.randomPwUrl, filename);
      } catch (e) {
        setLinkEnabled(el.exportRandomPwBtn, false, '', 'random-passwords.csv');
      }
    } else {
      if (state.randomPwUrl) { URL.revokeObjectURL(state.randomPwUrl); state.randomPwUrl = null; }
      setLinkEnabled(el.exportRandomPwBtn, false, '', 'random-passwords.csv');
    }
  }

  function toggleDetailRandomPassword() {
    if (!state.detailResult || !el.detailRandomPwText) return;
    var pw = randomPwStore[state.detailResult.uid];
    if (!pw) return;
    detailRandomPwShown = !detailRandomPwShown;
    if (detailRandomPwShown) {
      el.detailRandomPwText.textContent = pw;
      if (el.detailRandomPwToggle) el.detailRandomPwToggle.textContent = tr('security.hidePw');
    } else {
      el.detailRandomPwText.textContent = new Array(pw.length + 1).join('•');
      if (el.detailRandomPwToggle) el.detailRandomPwToggle.textContent = tr('security.showPw');
    }
  }

  async function copyDetailRandomPassword() {
    if (!state.detailResult) return;
    var pw = randomPwStore[state.detailResult.uid];
    if (!pw) return;
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(pw);
      } else {
        var ta = document.createElement('textarea');
        ta.value = pw; ta.style.position = 'fixed'; ta.style.opacity = '0';
        document.body.appendChild(ta); ta.select();
        document.execCommand('copy'); document.body.removeChild(ta);
      }
      setStatus('security.copied', null, 'success');
    } catch (e) {
      setStatus('security.copyFail', null, 'warn');
    }
  }

  // ------------------------------------------------------------------
  // 水印预设与参数记忆
  // ------------------------------------------------------------------'''
add('random-funcs',
    """    return bytes;
  }

  // ------------------------------------------------------------------
  // 水印预设与参数记忆
  // ------------------------------------------------------------------""",
    RANDOM_FUNCS)

# ============ M. processFileItem 生成每文件随机密码 ============
add('process-random-gen',
    """      var security = (opts && opts.security) || collectSecuritySettings();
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
      }""",
    """      var security = (opts && opts.security) || collectSecuritySettings();
      var itemRandomPassword = '';
      if (security.mode === 'random') {
        itemRandomPassword = generateRandomPassword();
        security = Object.assign({}, security, { randomPassword: itemRandomPassword });
      }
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
      }""")

# ============ N. 成功 return 前写内存 Map ============
add('process-return-uid',
    """      return {
        uid: 'r' + (state.nextResultId++),
        name: claimOutputName(desiredName, usedOut, conflictStrategy),""",
    """      var resultUid = 'r' + (state.nextResultId++);
      if (itemRandomPassword) randomPwStore[resultUid] = itemRandomPassword;
      return {
        uid: resultUid,
        name: claimOutputName(desiredName, usedOut, conflictStrategy),""")

# ============ O. renderResults 末尾刷新清单按钮 ============
add('render-update-link',
    """    updateCsvLink();
    buildSelectedZipLink();
    updateSelectAllState();""",
    """    updateCsvLink();
    updateRandomPwLink();
    buildSelectedZipLink();
    updateSelectAllState();""")

# ============ P. 详情弹窗填充随机密码 ============
add('detail-populate-random',
    """    if (el.detailSha256) {
      el.detailSha256.textContent = item.sha256 ? item.sha256 : tr('detail.none');
    }
    el.detailError.textContent = item.error || tr('detail.none');""",
    """    if (el.detailSha256) {
      el.detailSha256.textContent = item.sha256 ? item.sha256 : tr('detail.none');
    }
    if (el.detailRandomPwLabel && el.detailRandomPw) {
      var detailPw = (item.encryptionMode === 'random') ? randomPwStore[item.uid] : '';
      if (detailPw) {
        detailRandomPwShown = false;
        el.detailRandomPwLabel.hidden = false;
        el.detailRandomPw.hidden = false;
        el.detailRandomPwText.textContent = new Array(detailPw.length + 1).join('•');
        if (el.detailRandomPwToggle) el.detailRandomPwToggle.textContent = tr('security.showPw');
      } else {
        detailRandomPwShown = false;
        el.detailRandomPwLabel.hidden = true;
        el.detailRandomPw.hidden = true;
        el.detailRandomPwText.textContent = '';
      }
    }
    el.detailError.textContent = item.error || tr('detail.none');""")

# ============ Q. bindEvents 清单按钮 + 详情按钮 ============
add('bind-events-random',
    """    if (el.exportCsvBtn) {
      el.exportCsvBtn.addEventListener('click', function (e) {
        if (!el.exportCsvBtn.getAttribute('href')) {
          e.preventDefault();
          setStatus('status.csvEmpty', null, 'warn');
        }
      });
    }""",
    """    if (el.exportCsvBtn) {
      el.exportCsvBtn.addEventListener('click', function (e) {
        if (!el.exportCsvBtn.getAttribute('href')) {
          e.preventDefault();
          setStatus('status.csvEmpty', null, 'warn');
        }
      });
    }
    if (el.exportRandomPwBtn) {
      el.exportRandomPwBtn.addEventListener('click', function (e) {
        if (!el.exportRandomPwBtn.getAttribute('href')) {
          e.preventDefault();
          setStatus('security.randomListEmpty', null, 'warn');
        }
      });
    }
    if (el.detailRandomPwToggle) {
      el.detailRandomPwToggle.addEventListener('click', toggleDetailRandomPassword);
    }
    if (el.detailRandomPwCopy) {
      el.detailRandomPwCopy.addEventListener('click', copyDetailRandomPassword);
    }""")

# ============ R1. clearFiles 清空 Map ============
add('clear-files-store',
    """    state.selectedFiles = {};
    state.results = [];
    state.zip = null;""",
    """    state.selectedFiles = {};
    state.results = [];
    randomPwStore = {};
    state.zip = null;""")

# ============ R2. generate 新开批次清空 Map ============
add('new-run-store',
    """    state.results = [];
    state.selectedResults = {};
    state.zip = null;""",
    """    state.results = [];
    randomPwStore = {};
    state.selectedResults = {};
    state.zip = null;""")

# ============ T. 关闭详情清理明文状态 ============
add('close-detail-cleanup',
    """    el.resultDetailModal.hidden = true;
    state.detailResult = null;
    document.body.style.overflow = '';""",
    """    el.resultDetailModal.hidden = true;
    state.detailResult = null;
    detailRandomPwShown = false;
    if (el.detailRandomPwText) el.detailRandomPwText.textContent = '';
    document.body.style.overflow = '';""")

# ============ S. 版本号 v1.16.0 -> v1.17.0（仅 4 处代码字面量） ============
add('version-span',
    '<span id="appVersion" class="app-version">v1.16.0</span>',
    '<span id="appVersion" class="app-version">v1.17.0</span>')
add('version-fallback-or',
    "|| 'v1.16.0'",
    "|| 'v1.17.0'",
    count=1)
add('version-fallback-colon',
    ": 'v1.16.0'",
    ": 'v1.17.0'",
    count=2)

# ============ 应用替换 ============
for name, old, new, count in REPLACEMENTS:
    actual = html.count(old)
    if actual != count:
        print(f'[FAIL] {name}: expected {count}, found {actual}')
        sys.exit(1)
    html = html.replace(old, new)
    print(f'[ok] {name}')

TARGET.write_text(html, encoding='utf-8')
sha = hashlib.sha256(TARGET.read_bytes()).hexdigest()
print(f'original_len={original_len} new_len={len(html)}')
print(f'sha256={sha}')
print('backup=', BACKUP)
