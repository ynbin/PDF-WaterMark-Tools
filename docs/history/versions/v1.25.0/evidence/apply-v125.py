#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v1.25.0 事务补丁：NAS/受限环境适配(A/Z) + 批次失败汇总(C) + 移动拍照(S) + i18n 门禁(Y 由 static-check 承担)。
每组 old 必须唯一命中(expected count)，任一不符则整体不写回。
基线：v1.24.0 SHA256 47b79fb944efe554c92e3fa2f0dc4184aac79049f3b1fe4e701e3259e745f15a
"""
import sys, hashlib, pathlib

P = pathlib.Path("/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html")
text = P.read_text(encoding="utf-8")
orig_sha = hashlib.sha256(text.encode("utf-8")).hexdigest()

patches = []
def add(name, old, new, count=1):
    patches.append((name, old, new, count))

# ---------- G01 版本号：v1.24.0 -> v1.25.0（期望 9 处，均为当前版本标识） ----------
assert text.count("v1.24.0") == 9, "v1.24.0 count=%d != 9，停止以免误替换" % text.count("v1.24.0")
text = text.replace("v1.24.0", "v1.25.0")

# ---------- G02 CSS 追加 ----------
add("G02-css",
r"""@media (max-width:640px){ .metadata-grid { grid-template-columns:1fr; } }
</style>""",
r"""@media (max-width:640px){ .metadata-grid { grid-template-columns:1fr; } }
/* ===== v1.25.0 NAS/受限环境适配 · 批次失败汇总 · 移动拍照导入 ===== */
.nas-help-details { margin:10px 0 2px; text-align:left; border:1px solid var(--rule); border-radius:10px; background:var(--sheet); padding:8px 12px; }
.nas-help-details > summary { cursor:pointer; font-weight:700; color:var(--ink); padding:2px 0; }
.nas-help-body { margin-top:8px; font-size:13px; line-height:1.7; color:var(--ink); }
.nas-help-body p { margin:6px 0; }
.nas-help-body ol { margin:6px 0 6px 20px; padding:0; }
.nas-help-body li { margin:4px 0; }
#chooseCameraBtn { display:none; }
@media (max-width:820px), (pointer:coarse) { #chooseCameraBtn { display:inline-flex; } }
.failure-summary { margin:10px 0 4px; border:1px solid rgba(212,106,94,.55); background:rgba(212,106,94,.08); border-radius:10px; padding:10px 14px; }
.failure-summary-head { display:flex; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap; margin-bottom:8px; }
.failure-summary-head strong { color:var(--ink); }
.failure-summary-list { list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:8px; }
.failure-group { border-top:1px dashed var(--rule); padding-top:8px; }
.failure-group:first-child { border-top:none; padding-top:0; }
.failure-group-head { display:flex; align-items:baseline; gap:8px; flex-wrap:wrap; }
.failure-group-msg { font-size:13px; font-weight:600; color:#A8322B; }
:root[data-theme="dark"] .failure-group-msg { color:#E88A82; }
.failure-group-count { font-size:12px; color:var(--ink); opacity:.65; }
.failure-group-files { list-style:disc; margin:4px 0 0 20px; padding:0; font-size:12px; color:var(--ink); opacity:.85; }
.failure-group-files li { margin:2px 0; word-break:break-all; }
</style>""")

# ---------- G03 S 拍照按钮 ----------
add("G03-camera-btn",
r"""          <button type="button" id="chooseFolderBtn" class="btn btn-secondary" data-i18n="btn.chooseFolder">选择文件夹</button>
        </div>""",
r"""          <button type="button" id="chooseFolderBtn" class="btn btn-secondary" data-i18n="btn.chooseFolder">选择文件夹</button>
          <button type="button" id="chooseCameraBtn" class="btn btn-secondary" data-i18n="btn.chooseCamera" aria-label="拍照或从相册选择图片" data-i18n-aria="camera.aria">拍照 / 相册</button>
        </div>""")

# ---------- G04 S 拍照 input ----------
add("G04-camera-input",
r"""        <input type="file" id="folderInput" webkitdirectory directory multiple hidden>""",
r"""        <input type="file" id="folderInput" webkitdirectory directory multiple hidden>
        <input type="file" id="cameraInput" accept="image/*" capture="environment" hidden>""")

# ---------- G05 Z NAS 引导 details ----------
add("G05-nas-help",
r"""        <p class="drop-sub" data-i18n="drop.paste">也可直接粘贴截图或文件（Ctrl/⌘+V）</p>""",
r"""        <p class="drop-sub" data-i18n="drop.paste">也可直接粘贴截图或文件（Ctrl/⌘+V）</p>
        <details class="nas-help-details">
          <summary data-i18n="nasHelp.summary">在 NAS / 局域网服务器上选择文件？</summary>
          <div class="nas-help-body">
            <p data-i18n="nasHelp.intro">浏览器安全沙箱只允许网页选择「当前运行浏览器的这台设备」上的文件，不能直接浏览 NAS 目录，这是浏览器限制而非工具故障。可按下面任一方式把 NAS 文件交给本工具；文件仍在本机浏览器处理，不会上传。</p>
            <ol>
              <li data-i18n="nasHelp.smb">方式一 · SMB 映射：在电脑文件资源管理器地址栏输入网络路径 \\NAS-IP\共享文件夹（例如 \\192.168.1.3\Public；IP 与共享名按你的 NAS 实际填写），回车后在「选择文件」对话框进入该网络盘选择文件。</li>
              <li data-i18n="nasHelp.filestation">方式二 · File Station：登录 QTS 的 File Station，把需要处理的文件下载到本机，再用「选择文件」导入。</li>
            </ol>
            <p data-i18n="nasHelp.note">说明：本离线单文件版不包含服务端目录接口，无法在网页内直接列出 NAS 目录。</p>
          </div>
        </details>""")

# ---------- G06 A 加密降级提示条 ----------
add("G06-insecure-hint-html",
r"""            </select>
            <small data-i18n="security.modeHint">""",
r"""            </select>
            <p id="insecureContextHint" class="random-pw-warn" hidden data-i18n="security.insecureContextHint"></p>
            <small data-i18n="security.modeHint">""")

# ---------- G07 C 失败汇总容器 ----------
add("G07-failure-summary-html",
r"""      <p id="randomExportHint" class="random-pw-warn" hidden></p>""",
r"""      <p id="randomExportHint" class="random-pw-warn" hidden></p>
      <div id="failureSummary" class="failure-summary" hidden>
        <div class="failure-summary-head">
          <strong data-i18n="failure.title">批次失败汇总</strong>
          <button type="button" id="copyAllFailuresBtn" class="btn btn-secondary btn-small" data-i18n="failure.copyAll">复制全部失败诊断</button>
        </div>
        <ul id="failureSummaryList" class="failure-summary-list"></ul>
      </div>""")

# ---------- G08 el 缓存 A ----------
add("G08-el-insecure",
r"""    pdfSecurityMode: document.getElementById('pdfSecurityMode'),""",
r"""    pdfSecurityMode: document.getElementById('pdfSecurityMode'),
    insecureContextHint: document.getElementById('insecureContextHint'),""")

# ---------- G09 el 缓存 C ----------
add("G09-el-failure",
r"""    resultStats: document.getElementById('resultStats'),""",
r"""    resultStats: document.getElementById('resultStats'),
    failureSummary: document.getElementById('failureSummary'),
    failureSummaryList: document.getElementById('failureSummaryList'),
    copyAllFailuresBtn: document.getElementById('copyAllFailuresBtn'),""")

# ---------- G10 el 缓存 S ----------
add("G10-el-camera",
r"""    chooseFolderBtn: document.getElementById('chooseFolderBtn'),
    fileInput: document.getElementById('fileInput'),
    folderInput: document.getElementById('folderInput'),""",
r"""    chooseFolderBtn: document.getElementById('chooseFolderBtn'),
    chooseCameraBtn: document.getElementById('chooseCameraBtn'),
    fileInput: document.getElementById('fileInput'),
    folderInput: document.getElementById('folderInput'),
    cameraInput: document.getElementById('cameraInput'),""")

# ---------- G11 A 守卫函数 ----------
add("G11-insecure-guard-fn",
r"""    if (el.randomPwField) el.randomPwField.hidden = !random;
  }

  function initSecurityFields() {""",
r"""    if (el.randomPwField) el.randomPwField.hidden = !random;
  }

  function isWebCryptoSecure() {
    return window.isSecureContext !== false && !!(window.crypto && window.crypto.subtle);
  }

  function applyInsecureContextGuard() {
    if (!el.pdfSecurityMode) return;
    if (isWebCryptoSecure()) {
      Array.prototype.forEach.call(el.pdfSecurityMode.options, function (o) { o.disabled = false; });
      if (el.insecureContextHint) el.insecureContextHint.hidden = true;
      return;
    }
    var secureValues = ['open-password', 'permissions', 'random'];
    Array.prototype.forEach.call(el.pdfSecurityMode.options, function (o) {
      if (secureValues.indexOf(o.value) >= 0) o.disabled = true;
    });
    el.pdfSecurityMode.value = 'none';
    updateSecurityFields();
    if (el.insecureContextHint) {
      el.insecureContextHint.hidden = false;
      el.insecureContextHint.textContent = tr('security.insecureContextHint');
    }
  }

  function initSecurityFields() {""")

# ---------- G12 A 启动调用 ----------
add("G12-insecure-guard-boot",
r"""  initSecurityFields();
  customWmPresets = loadCustomWmPresets();""",
r"""  initSecurityFields();
  applyInsecureContextGuard();
  customWmPresets = loadCustomWmPresets();""")

# ---------- G13 A 运行时兜底 ----------
add("G13-insecure-runtime-guard",
r"""      if (security.mode !== 'none') {
        // 加密失败会直接抛错进入失败分支，绝不回退输出未加密文件冒充成功
        finalBytes = await applyPdfEncryption(bytes, security);""",
r"""      if (security.mode !== 'none') {
        // 加密失败会直接抛错进入失败分支，绝不回退输出未加密文件冒充成功
        if (!isWebCryptoSecure()) {
          throw new Error(tr('security.insecureContextBlocked'));
        }
        finalBytes = await applyPdfEncryption(bytes, security);""")

# ---------- G14 C 失败汇总/复制函数 ----------
add("G14-failure-summary-fn",
r"""    setStatus(ok ? 'status.errorCopied' : 'status.errorCopyFailed', null, ok ? 'success' : 'error');
  }""",
r"""    setStatus(ok ? 'status.errorCopied' : 'status.errorCopyFailed', null, ok ? 'success' : 'error');
  }

  function getFailedResults() {
    return state.results.filter(function (it) { return it && !it.ok && !it.skipped; });
  }

  function failureGroupKey(item) {
    var msg = retranslateError(item.error || '');
    return String(msg || tr('err.processing')).slice(0, 120);
  }

  function renderFailureSummary() {
    if (!el.failureSummary) return;
    var failed = getFailedResults();
    if (state.running || !failed.length) {
      el.failureSummary.hidden = true;
      if (el.failureSummaryList) el.failureSummaryList.textContent = '';
      return;
    }
    var groups = {};
    var order = [];
    failed.forEach(function (it) {
      var key = failureGroupKey(it);
      if (!groups[key]) { groups[key] = []; order.push(key); }
      groups[key].push(it);
    });
    if (el.failureSummaryList) {
      el.failureSummaryList.textContent = '';
      order.forEach(function (key) {
        var items = groups[key];
        var li = document.createElement('li');
        li.className = 'failure-group';
        var head = document.createElement('div');
        head.className = 'failure-group-head';
        var msg = document.createElement('span');
        msg.className = 'failure-group-msg';
        msg.textContent = key;
        var count = document.createElement('span');
        count.className = 'failure-group-count';
        count.textContent = '×' + items.length;
        head.appendChild(msg);
        head.appendChild(count);
        li.appendChild(head);
        var files = document.createElement('ul');
        files.className = 'failure-group-files';
        items.forEach(function (it) {
          var f = document.createElement('li');
          f.textContent = it.sourceName || it.name || '';
          f.title = f.textContent;
          files.appendChild(f);
        });
        li.appendChild(files);
        el.failureSummaryList.appendChild(li);
      });
    }
    el.failureSummary.hidden = false;
  }

  function buildAllFailuresDiagnostic() {
    var version = el.appVersion ? el.appVersion.textContent.trim() : 'v1.25.0';
    var failed = getFailedResults();
    var lines = [
      tr('failure.diagnosticTitle', { version: version.replace(/^v/i, '') }),
      tr('diagnostic.time') + ': ' + new Date().toISOString(),
      tr('failure.total') + ': ' + failed.length
    ];
    failed.forEach(function (it, idx) {
      lines.push('');
      lines.push('[' + (idx + 1) + '] ' + (it.sourceName || it.name || ''));
      lines.push('  ' + tr('diagnostic.output') + ': ' + (it.name || ''));
      lines.push('  ' + tr('diagnostic.error') + ': ' + (it.error || ''));
    });
    return lines.join('\n');
  }

  async function copyAllFailures() {
    var ok = await copyTextToClipboard(buildAllFailuresDiagnostic());
    setStatus(ok ? 'status.failuresCopied' : 'status.errorCopyFailed', null, ok ? 'success' : 'error');
  }""")

# ---------- G15 C renderResults 末尾调用 ----------
add("G15-render-results-call",
r"""    el.saveMobileBtn.hidden = !(!busy && okCount &&
      window.OfflineDL && window.OfflineDL.canShareFiles());
    el.results.hidden = false;
  }""",
r"""    el.saveMobileBtn.hidden = !(!busy && okCount &&
      window.OfflineDL && window.OfflineDL.canShareFiles());
    renderFailureSummary();
    el.results.hidden = false;
  }""")

# ---------- G16 S+C 事件绑定 ----------
add("G16-events",
r"""      addFiles(list);
      e.target.value = '';
    });

    el.dropzone.addEventListener('dragover', function (e) {""",
r"""      addFiles(list);
      e.target.value = '';
    });

    if (el.chooseCameraBtn) {
      el.chooseCameraBtn.addEventListener('click', function () { if (el.cameraInput) el.cameraInput.click(); });
    }
    if (el.cameraInput) {
      el.cameraInput.addEventListener('change', function (e) {
        addFiles(e.target.files);
        e.target.value = '';
      });
    }
    if (el.copyAllFailuresBtn) {
      el.copyAllFailuresBtn.addEventListener('click', copyAllFailures);
    }

    el.dropzone.addEventListener('dragover', function (e) {""")

# ---------- G17 zh i18n ----------
add("G17-i18n-zh",
r"""或在各结果详情中复制密码。',""",
r"""或在各结果详情中复制密码。',
      'security.insecureContextHint': '当前通过非加密 HTTP 访问（如 http://NAS-IP:端口），浏览器禁用了本地加密能力，已自动切换为「不加密」以保证 PDF 正常生成。如需 AES-256 加密，请改用 HTTPS 或 localhost 打开本页；文件始终在本机浏览器处理，不会上传。',
      'security.insecureContextBlocked': '当前 HTTP 环境不支持本地加密（浏览器禁用了 WebCrypto）。请改用 HTTPS 或 localhost 打开本页，或选择「不加密」后重试。',
      'nasHelp.summary': '在 NAS / 局域网服务器上选择文件？',
      'nasHelp.intro': '浏览器安全沙箱只允许网页选择「当前运行浏览器的这台设备」上的文件，不能直接浏览 NAS 目录，这是浏览器限制而非工具故障。可按下面任一方式把 NAS 文件交给本工具；文件仍在本机浏览器处理，不会上传。',
      'nasHelp.smb': '方式一 · SMB 映射：在电脑文件资源管理器地址栏输入网络路径 \\\\NAS-IP\\共享文件夹（例如 \\\\192.168.1.3\\Public；IP 与共享名按你的 NAS 实际填写），回车后在「选择文件」对话框进入该网络盘选择文件。',
      'nasHelp.filestation': '方式二 · File Station：登录 QTS 的 File Station，把需要处理的文件下载到本机，再用「选择文件」导入。',
      'nasHelp.note': '说明：本离线单文件版不包含服务端目录接口，无法在网页内直接列出 NAS 目录。',
      'btn.chooseCamera': '拍照 / 相册',
      'camera.aria': '拍照或从相册选择图片',
      'failure.title': '批次失败汇总',
      'failure.copyAll': '复制全部失败诊断',
      'failure.total': '失败文件数',
      'failure.diagnosticTitle': 'PDF 水印工具 v{version} 批次失败诊断',
      'status.failuresCopied': '已复制全部失败诊断',""")

# ---------- G18 en i18n ----------
add("G18-i18n-en",
r"""or copy passwords from each result detail.',""",
r"""or copy passwords from each result detail.',
      'security.insecureContextHint': 'Served over plain HTTP (e.g. http://NAS-IP:port), the browser disables local cryptography. Encryption has been switched to "None" so PDFs can still be generated. For AES-256 encryption, open this page over HTTPS or localhost. Files are processed locally in your browser and never uploaded.',
      'security.insecureContextBlocked': 'Local encryption is unavailable on this HTTP page (WebCrypto disabled). Open this page over HTTPS or localhost, or choose "None" and retry.',
      'nasHelp.summary': 'Selecting files on a NAS / LAN server?',
      'nasHelp.intro': 'The browser sandbox only lets a web page pick files on the device running the browser; it cannot browse NAS folders directly. This is a browser limitation, not a tool bug. Use either method below to hand NAS files to this tool. Files are still processed locally in your browser and never uploaded.',
      'nasHelp.smb': 'Method 1 - SMB mapping: in File Explorer address bar enter the network path \\\\NAS-IP\\share (e.g. \\\\192.168.1.3\\Public; use your actual NAS IP and share name), press Enter, then pick files from that network drive in the file dialog.',
      'nasHelp.filestation': 'Method 2 - File Station: sign in to QTS File Station, download the files you need to this computer, then import them with "Choose files".',
      'nasHelp.note': 'Note: this offline single-file build has no server-side directory API and cannot list NAS folders inside the page.',
      'btn.chooseCamera': 'Camera / Photos',
      'camera.aria': 'Take a photo or choose an image from the gallery',
      'failure.title': 'Batch failure summary',
      'failure.copyAll': 'Copy all failure diagnostics',
      'failure.total': 'Failed files',
      'failure.diagnosticTitle': 'PDF Watermark Tool v{version} batch failure diagnostics',
      'status.failuresCopied': 'All failure diagnostics copied',""")

# ---------- 事务应用 ----------
for name, old, new, count in patches:
    c = text.count(old)
    if c != count:
        print("[FAIL] %s: expected %d match(es), got %d —— 已中止，文件未写回" % (name, count, c))
        sys.exit(1)
    text = text.replace(old, new)
    print("[ok] %s" % name)

P.write_text(text, encoding="utf-8")
new_sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
print("DONE orig=%s" % orig_sha)
print("DONE new =%s" % new_sha)
print("bytes=%d" % len(text.encode("utf-8")))
