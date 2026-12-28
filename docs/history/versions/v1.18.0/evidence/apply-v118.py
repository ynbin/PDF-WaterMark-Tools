#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.18.0 断言式补丁：在 v1.17.0 工作主文件上精准修改。
每组 (pid, old, new, expected_count)；任一 old 命中次数不符即中止，不写回。
可重放：先 cp /tmp/v118-build/before-v118.html 覆盖工作主文件，再运行本脚本。
"""
import pathlib
import sys

TARGET = pathlib.Path(
    "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
)

PATCHES = []

def add(pid, old, new, expected=1):
    PATCHES.append((pid, old, new, expected))

# ---------- 版本号：顶部显示 + 3 处运行兜底 ----------
add("P01-app-version-display",
    '<span id="appVersion" class="app-version">v1.17.0</span>',
    '<span id="appVersion" class="app-version">v1.18.0</span>')
add("P02a-app-version-fallback-or",
    "|| 'v1.17.0'",
    "|| 'v1.18.0'",
    1)
add("P02b-app-version-fallback-ternary",
    ": 'v1.17.0'",
    ": 'v1.18.0'",
    2)

# ---------- bug2 移动浅色：head 早期脚本无保存默认浅色 ----------
add("P03-head-default-light",
    """        var saved = window.localStorage.getItem('wb-image-pdf-theme-v1');
        var theme = saved === 'dark' || saved === 'light' ? saved :
          (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
        document.documentElement.setAttribute('data-theme', theme);""",
    """        var saved = window.localStorage.getItem('wb-image-pdf-theme-v1');
        // v1.18.0：无手动选择时默认浅色（与档案室浅色主视觉一致），避免手机系统深色/浏览器强制深色干扰；
        // 用户手动切换后仍写入 localStorage 并优先使用。
        var theme = saved === 'dark' || saved === 'light' ? saved : 'light';
        document.documentElement.setAttribute('data-theme', theme);""")

# ---------- bug2 CSS：color-scheme 声明 ----------
add("P04-root-color-scheme-light",
    ":root {",
    """:root {
  color-scheme: light;""")
add("P05-dark-color-scheme",
    ':root[data-theme="dark"] {',
    """:root[data-theme="dark"] {
  color-scheme: dark;""")

# ---------- bug2 移动端头部按钮排布 ----------
add("P06-mobile-header-buttons",
    """  .btn { min-height: 42px; }
  .btn-primary { width: 100%; }""",
    """  .btn { min-height: 42px; }
  .header-top { gap: 8px; }
  .header-top .btn { flex: 1 1 auto; min-width: 120px; }
  .btn-primary { width: 100%; }""")

# ---------- bug1 加密：open/random 收紧权限 + 独立随机 owner ----------
add("P07-encrypt-readonly-owner",
    """    if (security.mode === 'open-password') {
      return await window.PDFEncrypt.encryptPDF(bytes, security.openPassword, { algorithm: 'AES-256' });
    }
    if (security.mode === 'random') {
      if (!security.randomPassword) throw new Error(tr('err.encryptLib'));
      return await window.PDFEncrypt.encryptPDF(bytes, security.randomPassword, { algorithm: 'AES-256' });
    }""",
    """    // v1.18.0：打开密码/随机密码模式统一“只读 + 打印”权限位，并使用独立随机所有者密码。
    // owner 密码仅作为本次加密调用的局部变量参与 /O 派生，不写入内存 Map、CSV、日志、报告或控制台；
    // 用打开密码（user）打开时，标准阅读器按 /P 限制修改/复制/批注/提取/组装，owner 无人知晓故无法解除。
    var readOnlyEncryptOptions = {
      algorithm: 'AES-256',
      ownerPassword: generateRandomPassword(),
      allowPrinting: true,
      allowHighQualityPrint: true,
      allowModifying: false,
      allowCopying: false,
      allowAnnotating: false,
      allowFillingForms: false,
      allowExtraction: false,
      allowAssembly: false
    };
    if (security.mode === 'open-password') {
      return await window.PDFEncrypt.encryptPDF(bytes, security.openPassword, readOnlyEncryptOptions);
    }
    if (security.mode === 'random') {
      if (!security.randomPassword) throw new Error(tr('err.encryptLib'));
      return await window.PDFEncrypt.encryptPDF(bytes, security.randomPassword, readOnlyEncryptOptions);
    }""")

# ---------- bug1 UI：modeHint（HTML 静态） ----------
add("P08-mode-hint-html",
    '<small data-i18n="security.modeHint">打开密码是真正的内容加密；权限声明由阅读器自觉执行，可被绕过。密码仅在本次生成时使用，不会保存到本机。</small>',
    '<small data-i18n="security.modeHint">打开密码/随机密码为真正的 AES-256 内容加密并默认“只读+打印”；权限声明模式由阅读器自觉执行、可被绕过。随机打开密码仅存于当次内存并可主动导出清单，不写入本机存储。</small>')

# ---------- bug1 UI：security.note HTML 整行更新 + 新增 mobileHint ----------
add("P09-security-note-html",
    '          <p class="note security-note" data-i18n="security.note">说明：打开密码模式下没有密码无法打开 PDF；权限声明模式不加密内容、打开无需密码，仅在支持权限的阅读器中限制操作，专业工具可绕过；水印已烧入页面像素，可阻止普通文本选择，但不能阻止 OCR、截图或图像编辑；ZIP 打包本身不加密，但包内每个 PDF 已按所选方式加密；生成后可在结果详情或 CSV 中核对 SHA-256 指纹。</p>',
    """          <p id="securityMobileHint" class="note security-mobile-note" data-i18n="security.mobileHint">手机兼容提示：AES-256 加密需较新的阅读器（推荐 Adobe Acrobat、新版 WPS、Chrome/Edge）；微信/QQ 内置预览或老旧手机阅读器可能不支持或忽略权限，请下载文件后用专业阅读器打开。任何离线 PDF 加密都无法阻止持正确密码者通过截图、打印为 PDF、提取页面图像或忽略权限的编辑器另存副本；水印已烧录在页面像素中。</p>
          <p class="note security-note" data-i18n="security.note">说明：① 打开密码/随机密码模式下，没有密码无法打开 PDF；用打开密码查看时，标准阅读器按权限位禁止修改、复制、批注、提取与组装（仅允许打印），所有者密码由工具随机生成且不保存，无法在阅读器中解除限制；权限位为建议性，专业工具或忽略权限的编辑器仍可能绕过。② 权限声明模式不加密内容、打开无需密码，仅在支持权限的阅读器中限制操作，专业工具可绕过。③ 水印已烧入页面像素，可阻止普通文本选择，但不能阻止 OCR、截图或图像编辑。④ ZIP 打包本身不加密，但包内每个 PDF 已按所选方式加密。⑤ 生成后可在结果详情或 CSV 中核对 SHA-256 指纹，用于发现文件被篡改。</p>""")

# ---------- bug1 i18n zh：modeHint / note / 新增 mobileHint ----------
add("P10-mode-hint-zh",
    "'security.modeHint': '打开密码是真正的内容加密；权限声明由阅读器自觉执行，可被绕过。密码仅在本次生成时使用，不会保存到本机。',",
    "'security.modeHint': '打开密码/随机密码为真正的 AES-256 内容加密并默认“只读+打印”；权限声明模式由阅读器自觉执行、可被绕过。随机打开密码仅存于当次内存并可主动导出清单，不写入本机存储。',")
add("P11-security-note-zh",
    "① 打开密码模式下，没有密码无法打开 PDF，也就无法直接编辑；② 权限声明模式不加密内容、打开无需密码，仅在支持权限的阅读器中限制操作，专业工具可绕过；",
    "① 打开密码/随机密码模式下，没有密码无法打开 PDF；用打开密码查看时，标准阅读器按权限位禁止修改、复制、批注、提取与组装（仅允许打印），所有者密码由工具随机生成且不保存，无法在阅读器中解除限制；权限位为建议性，专业工具或忽略权限的编辑器仍可能绕过；② 权限声明模式不加密内容、打开无需密码，仅在支持权限的阅读器中限制操作，专业工具可绕过；")
add("P12-mobile-hint-zh",
    "'security.randomLabel': '每文件随机打开密码（AES-256）',",
    """'security.mobileHint': '手机兼容提示：AES-256 加密需较新的阅读器（推荐 Adobe Acrobat、新版 WPS、Chrome/Edge）；微信/QQ 内置预览或老旧手机阅读器可能不支持或忽略权限，请下载文件后用专业阅读器打开。任何离线 PDF 加密都无法阻止持正确密码者通过截图、打印为 PDF、提取页面图像或忽略权限的编辑器另存副本；水印已烧录在页面像素中。',
  'security.randomLabel': '每文件随机打开密码（AES-256）',""")

# ---------- bug1 i18n en：modeHint / note / 新增 mobileHint ----------
add("P13-mode-hint-en",
    "'security.modeHint': 'An open password truly encrypts the content; permission flags are advisory and can be bypassed. Passwords are used only for this run and are never stored.',",
    "'security.modeHint': 'Open-password/random modes provide real AES-256 content encryption with read-only + printing permissions by default; the permissions-only mode relies on reader enforcement and can be bypassed. Random open passwords live only in memory for this run and can be exported as a list; they are never written to local storage.',")
add("P14-security-note-en",
    "(1) Open-password mode encrypts the PDF; without the password it cannot be opened or edited. (2) Permissions-only mode does not encrypt content and opens without a password; it only restricts actions in conforming readers and can be bypassed by dedicated tools.",
    "(1) Open-password and random-password modes encrypt the PDF; without the password it cannot be opened. When opened with the user password, conforming readers enforce the permission flags (printing allowed; modifying, copying, annotating, extraction and assembly disabled); the owner password is randomly generated and never stored, so restrictions cannot be removed in a reader. Permission flags are advisory and may be bypassed by dedicated tools or editors that ignore them. (2) Permissions-only mode does not encrypt content and opens without a password; it only restricts actions in conforming readers and can be bypassed by dedicated tools.")
add("P15-mobile-hint-en",
    "'security.randomLabel': 'Per-file random open password (AES-256)',",
    """'security.mobileHint': 'Mobile compatibility: AES-256 requires a recent reader (Adobe Acrobat, current WPS, Chrome/Edge recommended); in-app previews in WeChat/QQ or older mobile readers may not support it or may ignore permissions — download and open with a dedicated reader. No offline PDF encryption can stop a holder of the correct password from saving a copy via screenshots, print-to-PDF, page-image extraction, or an editor that ignores permissions; the watermark is burned into the page pixels.',
  'security.randomLabel': 'Per-file random open password (AES-256)',""")

# ---------- bug3 占位符：i18n 提示 zh/en + HTML ----------
add("P16-name-hint-zh",
    "'name.pdfHint': '支持 {original}、{name}、{ext}、{date}、{time}、{index}、{wm}；文件夹子目录会自动保留',",
    "'name.pdfHint': '支持 {original}（原文件名，不含扩展名）、{name}（同名主名）、{ext}（原扩展名，含点，如 .pdf）、{date}、{time}、{index}（序号，可写 {index:03d}）、{wm}；子目录自动保留；输出统一 .pdf，重复扩展名自动去重',")
add("P17-name-hint-en",
    "'name.pdfHint': 'Supports {original}, {name}, {ext}, {date}, {time}, {index}, {wm}; subfolder paths are preserved automatically',",
    "'name.pdfHint': 'Supports {original} (source name without extension), {name} (same base name), {ext} (source extension with dot, e.g. .pdf), {date}, {time}, {index} (use {index:03d} for padding), {wm}; subfolders are preserved; output always ends with .pdf and duplicate extensions are removed automatically',")
add("P18-name-hint-html",
    '<small data-i18n="name.pdfHint">支持 {original}、{name}、{ext}、{date}、{time}、{index}、{wm}；文件夹子目录会自动保留</small>',
    '<small data-i18n="name.pdfHint">支持 {original}（原文件名，不含扩展名）、{name}（同名主名）、{ext}（原扩展名，含点，如 .pdf）、{date}、{time}、{index}（序号，可写 {index:03d}）、{wm}；子目录自动保留；输出统一 .pdf，重复扩展名自动去重</small>')

# ---------- bug3 占位符：上下文语义 ----------
add("P19-name-context",
    """    return {
      dir: dir,
      base: base,
      name: name,
      ext: ext,
      original: base,
      date: parts.date,""",
    """    return {
      dir: dir,
      base: base,
      name: name,
      ext: ext ? '.' + ext.toLowerCase() : '',
      original: name,
      date: parts.date,""")

# ---------- bug3 占位符：支持 {index:03d} 格式 ----------
add("P20-index-format",
    """    var rendered = tpl.replace(/\\{([a-zA-Z]+)(?::\\d+)?\\}/g, function (match, key) {
      return Object.prototype.hasOwnProperty.call(replacements, key) ? replacements[key] : match;
    });""",
    """    var rendered = tpl.replace(/\\{([a-zA-Z]+)(?::([^}]+))?\\}/g, function (match, key, fmt) {
      if (!Object.prototype.hasOwnProperty.call(replacements, key)) return match;
      var value = replacements[key];
      if (key === 'index' && fmt) {
        var widthMatch = String(fmt).match(/^0*(\\d+)[dD]?$/);
        if (widthMatch) {
          var width = parseInt(widthMatch[1], 10);
          if (width > 0 && width <= 12) value = String(index).padStart(width, '0');
        }
      }
      return value;
    });""")

# ---------- bug3 占位符：末尾统一扩展名 + 智能去重 ----------
add("P21-ext-dedupe",
    """    rendered = sanitizeNamePart(rendered, extension === 'zip' ? 'output.zip' : 'output.pdf');
    var ext = extension === 'zip' ? '.zip' : '.pdf';
    if (rendered.toLowerCase().indexOf(ext) !== rendered.length - ext.length) {
      rendered = rendered.replace(/\\.pdf$/i, '').replace(/\\.zip$/i, '') + ext;
    }
    var maxLength = extension === 'zip' ? 120 : 160;
    if (rendered.length > maxLength) {
      rendered = rendered.slice(0, maxLength - ext.length) + ext;
    }
    return rendered;""",
    """    rendered = sanitizeNamePart(rendered, extension === 'zip' ? 'output.zip' : 'output.pdf');
    var ext = extension === 'zip' ? '.zip' : '.pdf';
    // v1.18.0：统一目标扩展名并智能去重。
    // 1) 已以目标扩展名结尾：折叠连续重复（sample-a.pdf.pdf -> sample-a.pdf）；
    // 2) 否则先去除末尾任意 1-10 位字母数字扩展名（photo.jpg -> photo），再补目标扩展名；
    // 3) 超长截断时保留目标扩展名。
    var targetLower = ext.toLowerCase();
    var renderedLower = rendered.toLowerCase();
    if (renderedLower.length >= targetLower.length &&
        renderedLower.slice(-targetLower.length) === targetLower) {
      rendered = rendered.replace(new RegExp('(' + ext.replace('.', '\\\\.') + ')+$', 'i'), ext);
    } else {
      rendered = rendered.replace(/\\.[A-Za-z0-9]{1,10}$/, '') + ext;
    }
    var maxLength = extension === 'zip' ? 120 : 160;
    if (rendered.length > maxLength) {
      rendered = rendered.slice(0, maxLength - ext.length) + ext;
    }
    return rendered;""")

# ---------- bug1 UI：mobile-note 样式 ----------
add("P22-mobile-note-css",
    ".security-note{margin:2px 0 0;line-height:1.6;}",
    """.security-note{margin:2px 0 0;line-height:1.6;}
.security-mobile-note{margin:6px 0 0;padding:8px 10px;border-radius:8px;background:rgba(47,107,82,.10);border:1px solid rgba(47,107,82,.30);font-size:12.5px;line-height:1.6;}""")


def main():
    text = TARGET.read_text(encoding="utf-8")
    errors = []
    for pid, old, new, expected in PATCHES:
        count = text.count(old)
        if count != expected:
            errors.append((pid, "expected=%d actual=%d" % (expected, count)))
            continue
        text = text.replace(old, new)
    if errors:
        print("PATCH COUNT MISMATCH (not written):")
        for pid, msg in errors:
            print("  -", pid, msg)
        sys.exit(1)
    TARGET.write_text(text, encoding="utf-8")
    print("OK applied %d patches; new size=%d bytes" % (len(PATCHES), TARGET.stat().st_size))


if __name__ == "__main__":
    main()
