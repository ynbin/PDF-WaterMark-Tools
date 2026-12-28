# -*- coding: utf-8 -*-
"""v1.26.0 事务补丁 Part1：版本号 / HTML 结构 / CSS / el 缓存 / zh-en i18n。
每组 old 必须命中 expected 次，否则整体不写回。"""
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

# P01 版本号全局替换（期望 11 处，均为产品版本标识）
rep("P01-version", "v1.25.0", "v1.26.0", 11)

# P05 E 入口按钮（config-row，historyBtn 之后）
rep("P05-env-entry",
    '        <button type="button" id="historyBtn" class="btn btn-secondary" data-i18n="btn.history">运行历史</button>',
    '        <button type="button" id="historyBtn" class="btn btn-secondary" data-i18n="btn.history">运行历史</button>\n'
    '        <button type="button" id="envCheckBtn" class="btn btn-secondary" data-i18n="env.open">环境自检</button>', 1)

# P04 B 历史导出/导入按钮（history-head，清空之前）
rep("P04-history-btns",
    '      <button type="button" id="clearHistoryBtn" class="btn btn-secondary btn-small" data-i18n="history.clear">清空历史</button>',
    '      <button type="button" id="exportHistoryBtn" class="btn btn-secondary btn-small" data-i18n="history.export">导出历史</button>\n'
    '      <button type="button" id="importHistoryBtn" class="btn btn-secondary btn-small" data-i18n="history.import">导入历史</button>\n'
    '      <button type="button" id="clearHistoryBtn" class="btn btn-secondary btn-small" data-i18n="history.clear">清空历史</button>', 1)

# P04 B 隐藏文件输入（historyPanel </section> 之后、resultDetailModal 之前）
rep("P04-history-input",
    '  </section>\n\n  <div id="resultDetailModal" class="modal-overlay result-detail-modal" hidden>',
    '  </section>\n\n'
    '  <input type="file" id="historyInput" accept="application/json,.json" hidden>\n\n'
    '  <div id="resultDetailModal" class="modal-overlay result-detail-modal" hidden>', 1)

# P06 W 详情导航组（modal-head 标题之后、关闭按钮之前）
rep("P06-detail-nav-html",
    '        <h2 id="resultDetailTitle" data-i18n="detail.title">结果详情</h2>',
    '        <h2 id="resultDetailTitle" data-i18n="detail.title">结果详情</h2>\n'
    '        <span class="detail-nav" role="group" aria-label="结果详情导航">\n'
    '          <button type="button" id="detailPrevBtn" class="btn btn-secondary btn-small" data-i18n="detail.prev">上一条</button>\n'
    '          <span id="detailNavLabel" class="detail-nav-label" aria-live="polite"></span>\n'
    '          <button type="button" id="detailNextBtn" class="btn btn-secondary btn-small" data-i18n="detail.next">下一条</button>\n'
    '        </span>', 1)

# P05 E 自检弹窗（globalError 之前）
ENV_MODAL = (
    '  <div id="envCheckModal" class="modal-overlay env-check-modal" hidden>\n'
    '    <div class="modal-dialog" role="dialog" aria-modal="true" aria-labelledby="envCheckTitle">\n'
    '      <div class="modal-head">\n'
    '        <h2 id="envCheckTitle" data-i18n="env.title">运行环境自检</h2>\n'
    '        <button type="button" id="envCheckClose" class="btn btn-secondary btn-small" data-i18n="btn.close">关闭</button>\n'
    '      </div>\n'
    '      <p class="env-check-intro" data-i18n="env.intro">以下检测均在本机浏览器内只读完成，不上传任何文件或数据。</p>\n'
    '      <ul id="envCheckList" class="env-check-list"></ul>\n'
    '    </div>\n'
    '  </div>\n\n'
)
rep("P05-env-modal",
    '  <p id="globalError" class="global-error" role="alert" hidden></p>',
    ENV_MODAL + '  <p id="globalError" class="global-error" role="alert" hidden></p>', 1)

# el 缓存：历史三元素
rep("P04-el-history",
    "    clearHistoryBtn: document.getElementById('clearHistoryBtn'),",
    "    clearHistoryBtn: document.getElementById('clearHistoryBtn'),\n"
    "    exportHistoryBtn: document.getElementById('exportHistoryBtn'),\n"
    "    importHistoryBtn: document.getElementById('importHistoryBtn'),\n"
    "    historyInput: document.getElementById('historyInput'),", 1)

# el 缓存：详情导航 + 环境自检
rep("P06-P05-el-detail-env",
    "    resultDetailModal: document.getElementById('resultDetailModal'),",
    "    resultDetailModal: document.getElementById('resultDetailModal'),\n"
    "    detailPrevBtn: document.getElementById('detailPrevBtn'),\n"
    "    detailNextBtn: document.getElementById('detailNextBtn'),\n"
    "    detailNavLabel: document.getElementById('detailNavLabel'),\n"
    "    envCheckBtn: document.getElementById('envCheckBtn'),\n"
    "    envCheckModal: document.getElementById('envCheckModal'),\n"
    "    envCheckList: document.getElementById('envCheckList'),\n"
    "    envCheckClose: document.getElementById('envCheckClose'),", 1)

# P07 CSS（唯一 </style> 前插入）
CSS = """/* v1.26.0 历史导入导出 / 详情导航 / 环境自检 */
.history-head{gap:8px;flex-wrap:wrap;}
.detail-nav{display:inline-flex;align-items:center;gap:8px;margin-left:12px;flex-wrap:wrap;}
.detail-nav-label{font-size:12px;color:var(--ink-soft);min-width:44px;text-align:center;font-variant-numeric:tabular-nums;}
.env-check-intro{margin:0 0 10px;color:var(--ink-soft);font-size:13px;line-height:1.6;}
.env-check-list{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:8px;}
.env-check-item{display:flex;gap:10px;align-items:flex-start;padding:9px 12px;border:1px solid var(--rule);border-radius:10px;background:var(--sheet);}
.env-check-dot{flex:0 0 auto;width:10px;height:10px;border-radius:50%;margin-top:5px;background:var(--ink-soft);}
.env-check-item.is-ok .env-check-dot{background:var(--verified);}
.env-check-item.is-warn .env-check-dot{background:var(--caution);}
.env-check-item.is-bad .env-check-dot{background:var(--seal);}
.env-check-main{min-width:0;flex:1;}
.env-check-name{font-weight:600;font-size:13px;color:var(--ink);}
.env-check-status{font-size:12px;color:var(--ink-soft);margin-left:6px;}
.env-check-advice{display:block;font-size:12px;color:var(--ink-soft);margin-top:3px;line-height:1.55;}
@media (max-width:640px){.detail-nav{margin-left:0;width:100%;}.detail-nav-label{flex:1;}}
</style>"""
rep("P07-css", "</style>", CSS, 1)

# P08 zh i18n（history.clearConfirm 行后集中插入）
ZH_KEYS = """      'history.clearConfirm': '确定清空本机运行历史吗？此操作不影响已生成的 PDF 文件。',
      'history.export': '导出历史',
      'history.import': '导入历史',
      'history.exported': '运行历史已导出为 JSON 备份',
      'history.imported': '已导入 {n} 条运行历史（合并去重，最多保留 20 条）',
      'history.importError': '历史文件解析失败，请选择本工具导出的 JSON 文件',
      'history.importEmpty': '文件中没有可导入的运行历史',
      'env.open': '环境自检',
      'env.title': '运行环境自检',
      'env.intro': '以下检测均在本机浏览器内只读完成，不上传任何文件或数据。',
      'env.ok': '正常',
      'env.warn': '注意',
      'env.bad': '不可用',
      'env.advice.secureContext': '当前为安全上下文（file://、localhost 或 https），本地加密可用。',
      'env.advice.insecureContext': '当前为明文 http 非安全上下文，AES 加密会被自动降级为“不加密”；如需加密请使用 https/localhost，或在本机以 file:// 打开。',
      'env.advice.webcryptoOk': 'WebCrypto 可用，支持 AES-256 本地加密。',
      'env.advice.webcryptoBad': 'WebCrypto 不可用，依赖它的加密模式将无法使用。',
      'env.advice.storageOk': '本地存储可读写，偏好与运行历史保存在本浏览器。',
      'env.advice.storageBad': '本地存储不可用（隐私模式/配额限制/被禁用），偏好可能无法保存，本次仍可处理文件。',
      'env.advice.clipboardOk': '剪贴板写入可用，可复制诊断文本。',
      'env.advice.clipboardWarn': '剪贴板 API 受限，复制功能可能需要手动选择文本。',
      'env.advice.wakeLockOk': '屏幕常亮可用，批量生成期间可保持屏幕不熄灭。',
      'env.advice.wakeLockWarn': '当前浏览器不支持屏幕常亮，将静默降级，不影响生成。',
      'env.advice.notifyOk': '完成通知可用。',
      'env.advice.notifyWarn': '完成通知未授权或不支持，将以页面状态提示。',
      'env.advice.pdfjsOk': 'PDF 解析库已加载，支持应用内预览与队列页数体检。',
      'env.advice.pdfjsBad': 'PDF 解析库未加载，预览/体检可能不可用；请刷新页面或使用完整离线文件。',
      'env.advice.offlineDlOk': '本地下载/Blob 能力可用。',
      'env.advice.offlineDlBad': '本地下载能力异常，可能影响结果下载。',
      'env.advice.baseOk': 'FileReader/Blob/TextEncoder 等基础 API 可用。',
      'env.advice.baseBad': '部分基础 API 缺失，建议使用较新的 Chrome/Edge/Firefox。',
      'env.advice.network': '本工具为单文件离线应用，零外部网络请求，文件不上传服务器。',
      'env.label.secureContext': '安全上下文',
      'env.label.webcrypto': 'WebCrypto 加密',
      'env.label.storage': '本地存储',
      'env.label.clipboard': '剪贴板',
      'env.label.wakelock': '屏幕常亮',
      'env.label.notify': '完成通知',
      'env.label.pdfjs': 'PDF 解析库',
      'env.label.offlineDl': '本地下载',
      'env.label.base': '基础 API',
      'env.label.runtime': '运行环境',
      'env.label.network': '网络与隐私',
      'detail.prev': '上一条',
      'detail.next': '下一条',
      'detail.navLabel': '{i}/{total}',"""
rep("P08-i18n-zh",
    "      'history.clearConfirm': '确定清空本机运行历史吗？此操作不影响已生成的 PDF 文件。',",
    ZH_KEYS, 1)

# P08 en i18n（对应 en history.clearConfirm 行后插入，键集合与 zh 完全一致）
EN_KEYS = """      'history.clearConfirm': 'Clear local run history? Generated PDF files will not be deleted.',
      'history.export': 'Export history',
      'history.import': 'Import history',
      'history.exported': 'Run history exported as a JSON backup',
      'history.imported': 'Imported {n} run records (merged & de-duplicated, up to 20)',
      'history.importError': 'Failed to parse history file. Please choose a JSON exported by this tool.',
      'history.importEmpty': 'No run history found in the file.',
      'env.open': 'Environment check',
      'env.title': 'Runtime environment check',
      'env.intro': 'All checks run read-only inside this browser; no files or data are uploaded.',
      'env.ok': 'OK',
      'env.warn': 'Warning',
      'env.bad': 'Unavailable',
      'env.advice.secureContext': 'Secure context (file://, localhost or https); local encryption is available.',
      'env.advice.insecureContext': 'Plain http non-secure context: AES encryption is automatically downgraded to "no encryption". Use https/localhost or open via file:// locally to encrypt.',
      'env.advice.webcryptoOk': 'WebCrypto is available, supporting AES-256 local encryption.',
      'env.advice.webcryptoBad': 'WebCrypto is unavailable; encryption modes relying on it cannot be used.',
      'env.advice.storageOk': 'Local storage is readable/writable; preferences and run history are kept in this browser.',
      'env.advice.storageBad': 'Local storage is unavailable (private mode / quota / disabled); preferences may not persist, but files can still be processed.',
      'env.advice.clipboardOk': 'Clipboard write is available for copying diagnostics.',
      'env.advice.clipboardWarn': 'Clipboard API is restricted; copying may require manual text selection.',
      'env.advice.wakeLockOk': 'Screen wake lock is available to keep the screen on during batch generation.',
      'env.advice.wakeLockWarn': 'Screen wake lock is not supported here and will degrade silently without affecting generation.',
      'env.advice.notifyOk': 'Completion notifications are available.',
      'env.advice.notifyWarn': 'Completion notifications are denied or unsupported; page status is used instead.',
      'env.advice.pdfjsOk': 'PDF parser is loaded; in-app preview and queue page-count check are available.',
      'env.advice.pdfjsBad': 'PDF parser is not loaded; preview/check may be unavailable. Refresh or use the full offline file.',
      'env.advice.offlineDlOk': 'Local download/Blob capability is available.',
      'env.advice.offlineDlBad': 'Local download capability is abnormal; result downloads may fail.',
      'env.advice.baseOk': 'FileReader/Blob/TextEncoder base APIs are available.',
      'env.advice.baseBad': 'Some base APIs are missing; a recent Chrome/Edge/Firefox is recommended.',
      'env.advice.network': 'This is a single-file offline app with zero external requests; files are never uploaded.',
      'env.label.secureContext': 'Secure context',
      'env.label.webcrypto': 'WebCrypto encryption',
      'env.label.storage': 'Local storage',
      'env.label.clipboard': 'Clipboard',
      'env.label.wakelock': 'Screen wake lock',
      'env.label.notify': 'Notifications',
      'env.label.pdfjs': 'PDF parser',
      'env.label.offlineDl': 'Local download',
      'env.label.base': 'Base APIs',
      'env.label.runtime': 'Runtime',
      'env.label.network': 'Network & privacy',
      'detail.prev': 'Previous',
      'detail.next': 'Next',
      'detail.navLabel': '{i}/{total}',"""
rep("P08-i18n-en",
    "      'history.clearConfirm': 'Clear local run history? Generated PDF files will not be deleted.',",
    EN_KEYS, 1)

# 原子写回
tmp = PATH + ".tmp-v126"
with open(tmp, "w", encoding="utf-8") as f:
    f.write(s)
os.replace(tmp, PATH)
new_len = len(s.encode("utf-8"))
print("WROTE %s -> %d bytes (delta %+d)" % (PATH, new_len, new_len - orig_len))
print("SHA256", hashlib.sha256(s.encode("utf-8")).hexdigest())
