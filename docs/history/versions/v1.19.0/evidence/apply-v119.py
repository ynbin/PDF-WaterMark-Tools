#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v1.19.0 断言式补丁：random 模式由“随机打开密码(user)”修正为
“空打开密码(user='') + 随机所有者密码(owner) + 仅打印 /P”。
open-password 与 permissions 模式保持不变。
任一 old 命中次数与预期不符即中止，不写回目标文件。
重放：先 cp before-v119.html 覆盖工作主文件，再 python3 apply-v119.py。
"""
import hashlib
import sys
import pathlib

TARGET = pathlib.Path(
    "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
)

REPLACEMENTS = [
    # ---------- 版本号（运行版本 4 处；历史分区注释保留 v1.18 字样） ----------
    ("P01-version-display",
     '<span id="appVersion" class="app-version">v1.18.0</span>',
     '<span id="appVersion" class="app-version">v1.19.0</span>',
     1),
    ("P02a-version-fallback-or",
     "|| 'v1.18.0'",
     "|| 'v1.19.0'",
     1),
    ("P02b-version-fallback-colon",
     ": 'v1.18.0'",
     ": 'v1.19.0'",
     2),

    # ---------- 核心：applyPdfEncryption 选项注入 ----------
    ("P03-apply-encryption-random-owner",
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
    }""",
     """    // v1.19.0：权限位模板（仅打印；修改/复制/批注/表单/提取/组装关闭），owner 密码按模式注入。
    // open-password：user=用户打开密码，owner=独立随机（不记录，v1.18 加固保留）。
    // random：user 传空字符串（打开免密），owner=每文件随机权限密码（存当次内存 Map，可主动导出 CSV）。
    // 空 user 打开后标准阅读器按 /P 限制操作，编辑等动作要求 owner 密码；/P 为建议性，可被忽略权限的工具绕过。
    var readOnlyPermOptions = {
      algorithm: 'AES-256',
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
      return await window.PDFEncrypt.encryptPDF(bytes, security.openPassword,
        Object.assign({}, readOnlyPermOptions, { ownerPassword: generateRandomPassword() }));
    }
    if (security.mode === 'random') {
      if (!security.randomPassword) throw new Error(tr('err.encryptLib'));
      return await window.PDFEncrypt.encryptPDF(bytes, '',
        Object.assign({}, readOnlyPermOptions, { ownerPassword: security.randomPassword }));
    }""",
     1),

    # ---------- 随机密码清单 CSV 表头 ----------
    ("P04-csv-header",
     "var rows = [['序号', '原始文件名', '输出文件名', '打开密码', 'SHA-256指纹', '生成时间']];",
     "var rows = [['序号', '原始文件名', '输出文件名', '所有者权限密码（打开/打印免密，编辑需密码）', 'SHA-256指纹', '生成时间']];",
     1),

    # ---------- HTML 静态文案 ----------
    ("P05-option-random",
     '<option value="random" data-i18n="security.modeRandom">每文件随机密码（16-18 位，仅本次显示）</option>',
     '<option value="random" data-i18n="security.modeRandom">每文件随机权限密码（打开/打印免密，16-18 位）</option>',
     1),
    ("P06-mode-hint-html",
     '<small data-i18n="security.modeHint">打开密码/随机密码为真正的 AES-256 内容加密并默认“只读+打印”；权限声明模式由阅读器自觉执行、可被绕过。随机打开密码仅存于当次内存并可主动导出清单，不写入本机存储。</small>',
     '<small data-i18n="security.modeHint">打开密码模式需密码才能打开；随机权限密码模式打开与打印免密，编辑/复制/批注等操作在标准阅读器中需所有者密码；权限声明模式由阅读器自觉执行、可被绕过。随机权限密码仅存于当次内存并可主动导出清单，不写入本机存储。</small>',
     1),
    ("P07-random-label-html",
     '<span data-i18n="security.randomLabel">每文件随机打开密码（AES-256）</span>',
     '<span data-i18n="security.randomLabel">每文件随机权限密码（所有者，打开/打印免密）</span>',
     1),
    ("P08-random-hint-html",
     '<p class="note random-pw-hint" data-i18n="security.randomHint">将为每个 PDF 单独生成一个 16-18 位随机密码（含大写、小写、数字与英文符号）。密码只在本次生成后于结果详情中显示一次，并可主动导出密码清单；工具不会写入本机存储、结果 CSV、ZIP 清单或运行日志，关闭页面后无法找回。请在生成后立即导出并妥善保管，否则加密 PDF 将无法打开。</p>',
     '<p class="note random-pw-hint" data-i18n="security.randomHint">将为每个 PDF 单独生成一个 16-18 位随机所有者权限密码（含大写、小写、数字与英文符号）。该密码用于在标准阅读器中解除编辑、复制、批注等限制；PDF 打开与打印无需密码。密码只在本次生成后于结果详情中显示一次，并可主动导出清单；工具不会写入本机存储、结果 CSV、ZIP 清单或运行日志。若不导出，关闭页面后无法找回该权限密码（但不影响 PDF 打开与打印，只是无法在阅读器中解除编辑限制）。</p>',
     1),
    ("P09-random-warn-html",
     '<p class="random-pw-warn" data-i18n="security.randomWarn">注意：随机密码不记录、不可找回；不导出清单就关闭页面，对应 PDF 将永久无法打开。ZIP 容器本身不加密，包内每个 PDF 已独立加密。</p>',
     '<p class="random-pw-warn" data-i18n="security.randomWarn">注意：随机权限密码不记录、不可找回；不导出清单则无法在标准阅读器中解除编辑限制（PDF 仍可正常打开与打印）。权限位为建议性，忽略权限的编辑器或专业工具仍可能绕过；ZIP 容器本身不加密，包内每个 PDF 已独立加密。</p>',
     1),
    ("P10-security-note-html",
     '<p class="note security-note" data-i18n="security.note">说明：① 打开密码/随机密码模式下，没有密码无法打开 PDF；用打开密码查看时，标准阅读器按权限位禁止修改、复制、批注、提取与组装（仅允许打印），所有者密码由工具随机生成且不保存，无法在阅读器中解除限制；权限位为建议性，专业工具或忽略权限的编辑器仍可能绕过。② 权限声明模式不加密内容、打开无需密码，仅在支持权限的阅读器中限制操作，专业工具可绕过。③ 水印已烧入页面像素，可阻止普通文本选择，但不能阻止 OCR、截图或图像编辑。④ ZIP 打包本身不加密，但包内每个 PDF 已按所选方式加密。⑤ 生成后可在结果详情或 CSV 中核对 SHA-256 指纹，用于发现文件被篡改。</p>',
     '<p class="note security-note" data-i18n="security.note">说明：① 打开密码模式下，没有密码无法打开 PDF；随机权限密码模式下，PDF 打开与打印无需密码，用标准阅读器打开后，修改、复制、批注、提取与组装等操作需输入随机所有者密码（仅允许打印），该所有者密码由工具随机生成、仅存当次内存并可主动导出，不写入本机存储；权限位为建议性，专业工具或忽略权限的编辑器仍可能绕过。② 权限声明模式打开无需密码，仅在支持权限的阅读器中限制操作，专业工具可绕过。③ 水印已烧入页面像素，可阻止普通文本选择，但不能阻止 OCR、截图或图像编辑。④ ZIP 打包本身不加密，但包内每个 PDF 已按所选方式加密。⑤ 生成后可在结果详情或 CSV 中核对 SHA-256 指纹，用于发现文件被篡改。</p>',
     1),
    ("P11-export-list-html",
     'download hidden data-i18n="security.exportList">导出随机密码清单</a>',
     'download hidden data-i18n="security.exportList">导出随机权限密码清单</a>',
     1),
    ("P12-detail-random-label-html",
     '<dt id="detailRandomPwLabel" data-i18n="detail.randomPassword" hidden>随机打开密码（仅本次显示）</dt>',
     '<dt id="detailRandomPwLabel" data-i18n="detail.randomPassword" hidden>随机权限密码（所有者，仅本次显示）</dt>',
     1),

    # ---------- 中文 i18n ----------
    ("P13-zh-mode-hint",
     "'security.modeHint': '打开密码/随机密码为真正的 AES-256 内容加密并默认“只读+打印”；权限声明模式由阅读器自觉执行、可被绕过。随机打开密码仅存于当次内存并可主动导出清单，不写入本机存储。',",
     "'security.modeHint': '打开密码模式需密码才能打开；随机权限密码模式打开与打印免密，编辑/复制/批注等操作在标准阅读器中需所有者密码；权限声明模式由阅读器自觉执行、可被绕过。随机权限密码仅存于当次内存并可主动导出清单，不写入本机存储。',",
     1),
    ("P14-zh-note",
     "'security.note': '说明：① 打开密码/随机密码模式下，没有密码无法打开 PDF；用打开密码查看时，标准阅读器按权限位禁止修改、复制、批注、提取与组装（仅允许打印），所有者密码由工具随机生成且不保存，无法在阅读器中解除限制；权限位为建议性，专业工具或忽略权限的编辑器仍可能绕过；② 权限声明模式不加密内容、打开无需密码，仅在支持权限的阅读器中限制操作，专业工具可绕过；③ 水印已烧入页面像素，可阻止普通文本选择，但不能阻止 OCR、截图或图像编辑；④ ZIP 打包本身不加密，但包内每个 PDF 已按所选方式加密；⑤ 生成后可在结果详情或 CSV 中核对 SHA-256 指纹，用于发现文件被篡改。',",
     "'security.note': '说明：① 打开密码模式下，没有密码无法打开 PDF；随机权限密码模式下，PDF 打开与打印无需密码，用标准阅读器打开后，修改、复制、批注、提取与组装等操作需输入随机所有者密码（仅允许打印），该所有者密码由工具随机生成、仅存当次内存并可主动导出，不写入本机存储；权限位为建议性，专业工具或忽略权限的编辑器仍可能绕过；② 权限声明模式打开无需密码，仅在支持权限的阅读器中限制操作，专业工具可绕过；③ 水印已烧入页面像素，可阻止普通文本选择，但不能阻止 OCR、截图或图像编辑；④ ZIP 打包本身不加密，但包内每个 PDF 已按所选方式加密；⑤ 生成后可在结果详情或 CSV 中核对 SHA-256 指纹，用于发现文件被篡改。',",
     1),
    ("P15-zh-mode-random",
     "'security.modeRandom': '每文件随机密码（16-18 位，仅本次显示）',",
     "'security.modeRandom': '每文件随机权限密码（打开/打印免密，16-18 位）',",
     1),
    ("P16-zh-random-label",
     "'security.randomLabel': '每文件随机打开密码（AES-256）',",
     "'security.randomLabel': '每文件随机权限密码（所有者，打开/打印免密）',",
     1),
    ("P17-zh-random-hint",
     "'security.randomHint': '将为每个 PDF 单独生成一个 16-18 位随机密码（含大写、小写、数字与英文符号）。密码只在本次生成后于结果详情中显示一次，并可主动导出密码清单；工具不会写入本机存储、结果 CSV、ZIP 清单或运行日志，关闭页面后无法找回。请在生成后立即导出并妥善保管，否则加密 PDF 将无法打开。',",
     "'security.randomHint': '将为每个 PDF 单独生成一个 16-18 位随机所有者权限密码（含大写、小写、数字与英文符号）。该密码用于在标准阅读器中解除编辑、复制、批注等限制；PDF 打开与打印无需密码。密码只在本次生成后于结果详情中显示一次，并可主动导出清单；工具不会写入本机存储、结果 CSV、ZIP 清单或运行日志。若不导出，关闭页面后无法找回该权限密码（但不影响 PDF 打开与打印，只是无法在阅读器中解除编辑限制）。',",
     1),
    ("P18-zh-random-warn",
     "'security.randomWarn': '注意：随机密码不记录、不可找回；不导出清单就关闭页面，对应 PDF 将永久无法打开。ZIP 容器本身不加密，包内每个 PDF 已独立加密。',",
     "'security.randomWarn': '注意：随机权限密码不记录、不可找回；不导出清单则无法在标准阅读器中解除编辑限制（PDF 仍可正常打开与打印）。权限位为建议性，忽略权限的编辑器或专业工具仍可能绕过；ZIP 容器本身不加密，包内每个 PDF 已独立加密。',",
     1),
    ("P19-zh-export-list",
     "'security.exportList': '导出随机密码清单',",
     "'security.exportList': '导出随机权限密码清单',",
     1),
    ("P20-zh-random-list-exported",
     "'security.randomListExported': '已导出 {n} 个随机密码，请立即妥善保存；工具不会再次显示或找回',",
     "'security.randomListExported': '已导出 {n} 个随机权限密码（所有者），请立即妥善保存；工具不会再次显示或找回',",
     1),
    ("P21-zh-detail-random-password",
     "'detail.randomPassword': '随机打开密码（仅本次显示）'",
     "'detail.randomPassword': '随机权限密码（所有者，仅本次显示）'",
     1),
    ("P22-zh-detail-encrypted-random",
     "'detail.encryptedAes': '已加密（AES-256 打开密码）',",
     "'detail.encryptedAes': '已加密（AES-256 打开密码）',\n      'detail.encryptedRandom': '已加密（AES-256 随机权限密码，打开/打印免密）',",
     1),

    # ---------- 英文 i18n ----------
    ("P23-en-mode-hint",
     "'security.modeHint': 'Open-password/random modes provide real AES-256 content encryption with read-only + printing permissions by default; the permissions-only mode relies on reader enforcement and can be bypassed. Random open passwords live only in memory for this run and can be exported as a list; they are never written to local storage.',",
     "'security.modeHint': 'The open-password mode requires a password to open; the random-permission mode opens and prints without a password, while editing/copying/annotating require the owner password in conforming readers; the permissions-only mode relies on reader enforcement and can be bypassed. Random permission passwords live only in memory for this run and can be exported as a list; they are never written to local storage.',",
     1),
    ("P24-en-note",
     "'security.note': 'Notes: (1) Open-password and random-password modes encrypt the PDF; without the password it cannot be opened. When opened with the user password, conforming readers enforce the permission flags (printing allowed; modifying, copying, annotating, extraction and assembly disabled); the owner password is randomly generated and never stored, so restrictions cannot be removed in a reader. Permission flags are advisory and may be bypassed by dedicated tools or editors that ignore them. (2) Permissions-only mode does not encrypt content and opens without a password; it only restricts actions in conforming readers and can be bypassed by dedicated tools. (3) The watermark is burned into page pixels and blocks ordinary text selection, but not OCR, screenshots or image editing. (4) The ZIP itself is not encrypted, but every PDF inside is encrypted as selected. (5) After generation, verify the SHA-256 fingerprint in result details or CSV to detect tampering.',",
     "'security.note': 'Notes: (1) In open-password mode the PDF cannot be opened without the password. In random-permission mode the PDF opens and prints without a password; in conforming readers, modifying, copying, annotating, extraction and assembly require the random owner password (printing is allowed). The owner password is randomly generated, kept only in memory for this run and optionally exported; it is never written to local storage. Permission flags are advisory and may be bypassed by dedicated tools or editors that ignore them. (2) Permissions-only mode opens without a password and only restricts actions in conforming readers; it can be bypassed by dedicated tools. (3) The watermark is burned into page pixels and blocks ordinary text selection, but not OCR, screenshots or image editing. (4) The ZIP itself is not encrypted, but every PDF inside is encrypted as selected. (5) After generation, verify the SHA-256 fingerprint in result details or CSV to detect tampering.',",
     1),
    ("P25-en-mode-random",
     "'security.modeRandom': 'Per-file random password (16-18 chars, shown once)',",
     "'security.modeRandom': 'Per-file random permission password (open/print free, 16-18 chars)',",
     1),
    ("P26-en-random-label",
     "'security.randomLabel': 'Per-file random open password (AES-256)',",
     "'security.randomLabel': 'Per-file random permission password (owner; open/print free)',",
     1),
    ("P27-en-random-hint",
     "'security.randomHint': 'A separate 16-18 character random password (upper/lower case, digits and English symbols) is generated for each PDF. It is shown only once in the result details and can be exported as a password list on demand. The tool never writes it to local storage, the result CSV, the ZIP manifest or run logs; it cannot be recovered after the page closes. Export and store it immediately, otherwise the encrypted PDF cannot be opened.',",
     "'security.randomHint': 'A separate 16-18 character random owner permission password (upper/lower case, digits and English symbols) is generated for each PDF. It is used to remove editing/copying/annotating restrictions in conforming readers; opening and printing the PDF do not require a password. It is shown only once in the result details and can be exported as a password list on demand. The tool never writes it to local storage, the result CSV, the ZIP manifest or run logs. If not exported, it cannot be recovered after the page closes (this does not affect opening or printing; it only means editing restrictions cannot be removed in a reader).',",
     1),
    ("P28-en-random-warn",
     "'security.randomWarn': 'Warning: random passwords are not recorded and cannot be recovered. Closing the page without exporting the list makes the PDFs permanently unopenable. The ZIP container itself is not encrypted; each PDF inside is encrypted independently.',",
     "'security.randomWarn': 'Warning: random permission passwords are not recorded and cannot be recovered. Without exporting the list, editing restrictions cannot be removed in a conforming reader (the PDF still opens and prints normally). Permission flags are advisory and may be bypassed by editors or dedicated tools that ignore them. The ZIP container itself is not encrypted; each PDF inside is encrypted independently.',",
     1),
    ("P29-en-export-list",
     "'security.exportList': 'Export random password list',",
     "'security.exportList': 'Export random permission password list',",
     1),
    ("P30-en-random-list-exported",
     "'security.randomListExported': 'Exported {n} random passwords. Save them now; the tool cannot show or recover them again.',",
     "'security.randomListExported': 'Exported {n} random permission passwords (owner). Save them now; the tool cannot show or recover them again.',",
     1),
    ("P31-en-detail-random-password",
     "'detail.randomPassword': 'Random open password (shown this session only)'",
     "'detail.randomPassword': 'Random permission password (owner; shown this session only)'",
     1),
    ("P32-en-detail-encrypted-random",
     "'detail.encryptedAes': 'Encrypted (AES-256 open password)',",
     "'detail.encryptedAes': 'Encrypted (AES-256 open password)',\n      'detail.encryptedRandom': 'Encrypted (AES-256 random permission password; open/print free)',",
     1),

    # ---------- 详情加密状态：random 模式使用专用文案 ----------
    ("P33-detail-encryption-branch",
     """    if (el.detailEncryption) {
      el.detailEncryption.textContent = item.encrypted ? tr('detail.encryptedAes') : tr('detail.plain');
    }""",
     """    if (el.detailEncryption) {
      var encLabel = item.encrypted
        ? (item.encryptionMode === 'random' ? tr('detail.encryptedRandom') : tr('detail.encryptedAes'))
        : tr('detail.plain');
      el.detailEncryption.textContent = encLabel;
    }""",
     1),
]


def main():
    content = TARGET.read_text(encoding="utf-8")
    original = content
    for name, old, new, expected in REPLACEMENTS:
        count = content.count(old)
        if count != expected:
            print(f"[FAIL] {name}: expected {expected}, got {count}")
            print("---- old anchor ----")
            print(old[:400])
            sys.exit(1)
        content = content.replace(old, new)
        print(f"[OK] {name} x{count}")

    if content == original:
        print("[FAIL] no change produced")
        sys.exit(1)

    TARGET.write_text(content, encoding="utf-8")
    sha = hashlib.sha256(content.encode("utf-8")).hexdigest()
    print("NEW_SHA256", sha)
    print("NEW_BYTES", len(content.encode("utf-8")))
    print("ALL_REPLACEMENTS_APPLIED", len(REPLACEMENTS))


if __name__ == "__main__":
    main()
