#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.20.0 断言式补丁：加密选项收敛(R1/R3) + 详情加密状态与 permissions 文案(R2) + 缩进(R5) + 版本号。
每组 old 命中数必须等于 expected，否则中止且不写回。可重放：先 cp before-v120.html 工作主文件。"""
import hashlib
import pathlib
import sys

TARGET = pathlib.Path(
    "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
)

REPLACEMENTS = []

# ---------- P01：applyPdfEncryption 重构为 buildEncryptionOptions + 瘦 apply ----------
P01_OLD = """  async function applyPdfEncryption(bytes, security) {
    if (!window.PDFEncrypt || typeof window.PDFEncrypt.encryptPDF !== 'function') {
      throw new Error(tr('err.encryptLib'));
    }
    // v1.19.0：权限位模板（仅打印；修改/复制/批注/表单/提取/组装关闭），owner 密码按模式注入。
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
  }"""

P01_NEW = """  // v1.20.0：加密选项构建收敛。统一 open-password / random / permissions 三分支的
  // algorithm、权限字段与 owner 注入，避免重复字段列表；产物 /P 位与 v1.19 完全等价。
  // 权限位由内联库 buildPermissions 按 PDF 标准映射：bit3 打印 / bit4 修改 / bit5 复制 /
  // bit6 批注 / bit9 表单 / bit10 提取 / bit11 组装 / bit12 高清打印；bit7-8、bit13-32 为保留位。
  var SECURITY_ALGORITHM = 'AES-256';
  var READ_ONLY_PERMISSIONS = {
    allowPrinting: true,
    allowHighQualityPrint: true,
    allowModifying: false,
    allowCopying: false,
    allowAnnotating: false,
    allowFillingForms: false,
    allowExtraction: false,
    allowAssembly: false
  };

  function buildEncryptionOptions(security) {
    var mode = security.mode;
    if (mode === 'open-password') {
      // user=用户打开密码；owner=独立随机（不记录，v1.18 加固保留）。
      return Object.assign({ algorithm: SECURITY_ALGORITHM }, READ_ONLY_PERMISSIONS, {
        ownerPassword: generateRandomPassword()
      });
    }
    if (mode === 'random') {
      if (!security.randomPassword) throw new Error(tr('err.encryptLib'));
      // user 传空字符串（打开免密）；owner=每文件随机权限密码（存当次内存 Map，可主动导出 CSV）。
      return Object.assign({ algorithm: SECURITY_ALGORITHM }, READ_ONLY_PERMISSIONS, {
        ownerPassword: security.randomPassword
      });
    }
    if (mode === 'permissions') {
      var p = security.permissions || {};
      // 仅权限声明：user 为空（打开免密），owner 由用户设置；各权限位显式布尔化。
      return {
        algorithm: SECURITY_ALGORITHM,
        ownerPassword: security.ownerPassword,
        allowPrinting: !!p.allowPrinting,
        allowHighQualityPrint: !!p.allowHighQualityPrint,
        allowModifying: !!p.allowModifying,
        allowCopying: !!p.allowCopying,
        allowAnnotating: !!p.allowAnnotating,
        allowFillingForms: !!p.allowFillingForms,
        allowExtraction: !!p.allowExtraction,
        allowAssembly: !!p.allowAssembly
      };
    }
    return null; // none：不加密
  }

  async function applyPdfEncryption(bytes, security) {
    if (!window.PDFEncrypt || typeof window.PDFEncrypt.encryptPDF !== 'function') {
      throw new Error(tr('err.encryptLib'));
    }
    var options = buildEncryptionOptions(security);
    if (!options) return bytes;
    // open-password 用用户密码作为 user；random/permissions 传空字符串（打开免密）。
    var userPassword = security.mode === 'open-password' ? security.openPassword : '';
    return await window.PDFEncrypt.encryptPDF(bytes, userPassword, options);
  }"""
REPLACEMENTS.append(("P01-applyPdfEncryption-refactor", P01_OLD, P01_NEW, 1))

# ---------- P02a：新增 encryptionStatusKey ----------
P02A_OLD = "  function populateResultDetail() {"
P02A_NEW = """  // v1.20.0：结果详情加密状态文案解析。permissions 模式无打开密码，使用专用文案。
  function encryptionStatusKey(item) {
    if (!item || !item.encrypted) return 'detail.plain';
    if (item.encryptionMode === 'random') return 'detail.encryptedRandom';
    if (item.encryptionMode === 'permissions') return 'detail.encryptedPermissions';
    return 'detail.encryptedAes'; // open-password
  }

  function populateResultDetail() {"""
REPLACEMENTS.append(("P02a-encryptionStatusKey", P02A_OLD, P02A_NEW, 1))

# ---------- P02b：详情渲染改用 encryptionStatusKey ----------
P02B_OLD = """    if (el.detailEncryption) {
      var encLabel = item.encrypted
        ? (item.encryptionMode === 'random' ? tr('detail.encryptedRandom') : tr('detail.encryptedAes'))
        : tr('detail.plain');
      el.detailEncryption.textContent = encLabel;
    }"""
P02B_NEW = """    if (el.detailEncryption) {
      el.detailEncryption.textContent = tr(encryptionStatusKey(item));
    }"""
REPLACEMENTS.append(("P02b-detail-enc-label", P02B_OLD, P02B_NEW, 1))

# ---------- P03：zh 新增 detail.encryptedPermissions ----------
P03_OLD = """      'detail.encryptedRandom': '已加密（AES-256 随机权限密码，打开/打印免密）',
      'detail.plain': '未加密（图片化水印）',"""
P03_NEW = """      'detail.encryptedRandom': '已加密（AES-256 随机权限密码，打开/打印免密）',
      'detail.encryptedPermissions': '已加密（AES-256 权限声明，打开免密；编辑等操作需所有者密码）',
      'detail.plain': '未加密（图片化水印）',"""
REPLACEMENTS.append(("P03-zh-permissions-detail", P03_OLD, P03_NEW, 1))

# ---------- P04：en 新增 detail.encryptedPermissions ----------
P04_OLD = """      'detail.encryptedRandom': 'Encrypted (AES-256 random permission password; open/print free)',
      'detail.plain': 'Not encrypted (image-based watermark)',"""
P04_NEW = """      'detail.encryptedRandom': 'Encrypted (AES-256 random permission password; open/print free)',
      'detail.encryptedPermissions': 'Encrypted (AES-256 permissions-only; opens without a password; editing requires the owner password)',
      'detail.plain': 'Not encrypted (image-based watermark)',"""
REPLACEMENTS.append(("P04-en-permissions-detail", P04_OLD, P04_NEW, 1))

# ---------- P05：zh randomLabel 缩进对齐（R5） ----------
P05_OLD = "  'security.randomLabel': '每文件随机权限密码（所有者，打开/打印免密）',"
P05_NEW = "      'security.randomLabel': '每文件随机权限密码（所有者，打开/打印免密）',"
REPLACEMENTS.append(("P05-zh-randomLabel-indent", P05_OLD, P05_NEW, 1))

# ---------- P06：en randomLabel 缩进对齐（R5） ----------
P06_OLD = "  'security.randomLabel': 'Per-file random permission password (owner; open/print free)',"
P06_NEW = "      'security.randomLabel': 'Per-file random permission password (owner; open/print free)',"
REPLACEMENTS.append(("P06-en-randomLabel-indent", P06_OLD, P06_NEW, 1))

# ---------- P07：顶部版本显示 ----------
P07_OLD = '<span id="appVersion" class="app-version">v1.19.0</span>'
P07_NEW = '<span id="appVersion" class="app-version">v1.20.0</span>'
REPLACEMENTS.append(("P07-app-version-span", P07_OLD, P07_NEW, 1))

# ---------- P08：三处 fallback 版本字符串 ----------
REPLACEMENTS.append(("P08-fallback-version-strings", "'v1.19.0'", "'v1.20.0'", 3))


def main():
    content = TARGET.read_text(encoding="utf-8")
    original = content
    for name, old, new, expected in REPLACEMENTS:
        count = content.count(old)
        if count != expected:
            print(f"[FAIL] {name}: expected {expected}, got {count} —— 中止，未写回")
            sys.exit(1)
        content = content.replace(old, new)
        print(f"[OK] {name} (x{count})")
    if content == original:
        print("[FAIL] no change")
        sys.exit(1)
    TARGET.write_text(content, encoding="utf-8")
    print("NEW_SHA256", hashlib.sha256(content.encode("utf-8")).hexdigest())
    print("NEW_BYTES", len(content.encode("utf-8")))


if __name__ == "__main__":
    main()
