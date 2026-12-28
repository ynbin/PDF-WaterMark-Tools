# v1.20.0 实施记录（Implementation Notes）

- 版本：v1.20.0（MINOR：内部重构 + 一处用户可感知文案修正 + 加密库评估）
- 基线：v1.19.0（SHA `8b60b355647f678ed91b7f78c7bd0349bc4942dba26c6fbce4ce1ada341b18b2`，3,404,663 bytes）
- 最终：`pdf-watermark-tool.html` / `pdf-watermark-tool_v1.20.0.html`（SHA `53bded0c44d3bb2d48ef8e042efe19fe64f7c9516a584d9438945f1577f0f5c8`，3,405,808 bytes）
- 补丁：`/tmp/v120-build/apply-v120.py`（断言式，9 个替换组 P01–P08，P02 拆 a/b；任一锚点命中数不符即中止不写回；可由 `before-v120.html` 重放）

## 1. 触发与目标

v1.19.0 交付汇报末尾建议把「v1.18 顺延的源代码深度重构、permissions 详情文案统一、加密库权限位映射评估」放入 v1.20.0。用户回复「同意」。因「同意」宾语不明且深度重构属高投入，先以单选澄清，用户明确选择 **「启动 v1.20.0 全量」**：开展源代码深度重构 + permissions 模式详情文案统一 + 加密库权限位映射评估，先出方案再实施、完成后全量回归与归档交付。

## 2. 方案决策（候选评分）

在无 Git、单文件 3.4MB、E2E 仅覆盖 DOM 可观察行为的约束下，对三候选评分（用户价值 / 可行性 / 回归风险 / 维护成本 / 可测试性 / 安全合规 / 回滚难度）：

- **方案 A（选定）小步收敛型重构 + B/C 落地**：抽取 `buildEncryptionOptions` 统一加密三分支；抽取 `encryptionStatusKey` 并新增 permissions 详情文案；加密模块常量/注释收敛；新增 v1.20 专项 E2E；触碰行缩进修正。行为等价、E2E 可验证、回滚简单（整文件副本 + 断言补丁）。
- **方案 B（否决）大爆炸式结构重写**：拆分 `bindEvents`/`onParamChange`、`el/state` 模块化、`pwa/` 源拆分与构建链。无 Git 兜底、闭包与初始化顺序耦合深、E2E 不覆盖内部函数，回归风险与回滚难度高；建议 v1.21 先建 Git + 单元测试后再做。
- **方案 C（部分采纳）仅 B 文案 + C 测试**：风险最低但未回应「深度重构」诉求；其 B/C 内容已并入方案 A，不单独成版。

**版本号决策**：v1.20.0（MINOR）。含一处用户可感知文案修正（permissions 详情）与新增 i18n key，且项目历史手动升级一贯 minor `.0`（v1.5.0–v1.19.0）；v1.19.0 已 record 不可变。

## 3. 实际改动（仅 `pdf-watermark-tool.html`，9 组断言替换）

### 3.1 R1 加密选项构建收敛（P01）

`applyPdfEncryption`（原约 L5440–5484）重构为：

- 新增模块级常量 `SECURITY_ALGORITHM = 'AES-256'` 与 `READ_ONLY_PERMISSIONS`（8 个 `allow*`：打印/高清打印 true，其余 false）。
- 新增纯函数 `buildEncryptionOptions(security)`：
  - `open-password`：`Object.assign({algorithm}, READ_ONLY_PERMISSIONS, {ownerPassword: generateRandomPassword()})`；
  - `random`：先校验 `security.randomPassword` 非空（保留原错误），返回只读模板 + `ownerPassword: security.randomPassword`；
  - `permissions`：返回 `{algorithm, ownerPassword, 8 个 !!p.allow*}`（显式布尔化）；
  - 其余（none/未知）返回 `null`。
- `applyPdfEncryption` 只做库检查 → `buildEncryptionOptions` → `null` 时原样返回 bytes，否则按模式决定 user 密码（open 用 `security.openPassword`，random/permissions 传 `''`）后调用 `encryptPDF`。

等价性：open/random 的选项键集合与值与 v1.19 完全一致（`Object.assign` 复制模板、不修改共享常量）；permissions 仅键序变化、值相同；none 仍 `return bytes`。random 空值校验从分支内移到 `buildEncryptionOptions`，但仍在库检查之后、加密调用之前抛出同一 `tr('err.encryptLib')`。

### 3.2 R2 详情加密状态解析 + permissions 文案（P02a/P02b/P03/P04）

- 新增 `encryptionStatusKey(item)`：未加密→`detail.plain`；random→`detail.encryptedRandom`；permissions→`detail.encryptedPermissions`；其余（open-password）→`detail.encryptedAes`。
- `populateResultDetail` 原内联三元（对所有 `encrypted && mode!=='random'` 显示 `encryptedAes`）改为 `el.detailEncryption.textContent = tr(encryptionStatusKey(item))`。
- zh 新增 `detail.encryptedPermissions`：「已加密（AES-256 权限声明，打开免密；编辑等操作需所有者密码）」；en 同步：「Encrypted (AES-256 permissions-only; opens without a password; editing requires the owner password)」。
- 修正前缺陷：permissions 模式 user 为空、无打开密码，旧文案「已加密（AES-256 打开密码）」误导。

### 3.3 R3 加密模块常量/注释收敛（P01 内）

集中 `SECURITY_ALGORITHM`/`READ_ONLY_PERMISSIONS`，并在注释中写清 PDF 权限位映射（bit3/4/5/6/9/10/11/12，bit7-8、13-32 保留），纠正旧注释把 `0x40/0x80` 误当表单/辅助位的认知。**不做**全文件模式字符串替换（DOM value 契约不变，避免大面积断言补丁）；内联第三方加密库源码未改。

### 3.4 R5 风格修正（P05/P06）

zh/en `security.randomLabel` 由 2 空格缩进对齐为 6 空格（纯空白，无字符串变化）。

### 3.5 版本号（P07/P08）

顶部 `#appVersion` 显示 v1.19.0→v1.20.0；3 处运行兜底字符串 `'v1.19.0'`→`'v1.20.0'`（共 3 处，断言 count=3）。补丁后全文已无 `v1.19.0` 运行版本字面量（历史注释/CHANGELOG/归档不受影响）。

## 4. 实施中的偏差与修复（均为测试脚本问题，非产品缺陷）

1. **专项 E2E 位掩码错位（3 个 FAIL）**：初版脚本把 fill/extract/assemble/highPrint 的掩码误写为 `0x0200/0x0400/0x0800/0x1000`（整体多移一位，正确为 `0x0100/0x0200/0x0400/0x0800`），且 A3 全不勾时仍硬断言 `print_lowres=True`。首轮 41 项中 A1-clear、A3-clear、A3-allow-print 三项失败；实测 `/P`（A1 `0xfffff8c4`、A2 `0xfffffffc`、A3 `0xfffff0c0`）证明产品行为正确。修正掩码常量（`ALL_USER_BITS=0x0F3C`、`PRINT_HIGH=0x0804`）并将打印断言改为按 `expect_set` 动态判定后，**41/41 全绿**。
2. **smoke 版本断言过时**：v1.19 归档 `regression-smoke_test.py` L89 硬编码 `#appVersion == "v1.19.0"`，v1.20 主文件显示 v1.20.0 后断言失败。未改动 v1.19 不可变归档，而是复制到 `/tmp/v120-build/regression-smoke-v120.py` 将断言更新为 v1.20.0，复跑 `SMOKE_TEST_PASSED`；更新后的副本随 v1.20 归档。
3. **Python `str.splitlines()` 行号陷阱（沿用 v1.19 经验）**：定位一律用 Grep 工具或 Python `split('\n')`，避免 `\v\f\u2028\u2029` 被误当行分隔符导致行号偏移。

## 5. 关键技术事实（复核）

- PDF 权限位（整数 bit index = PDF 位号−1）：print `0x0004`、modify `0x0008`、copy `0x0010`、annotate `0x0020`、fill-forms `0x0100`、extract `0x0200`、assemble `0x0400`、high-quality-print `0x0800`；保留位 bit7/8=`0x00C0`、PDF bit13–32=`0xFFFFF000`。
- 内联库 `buildPermissions` 基础掩码 `0xFFFFF000|0xC0 = 0xFFFFFC00`（保留位恒 1），8 个 `allow*` 映射正确；`computePerms` 生成 AES-256 `/Perms`，`/P` 字典写入加密字典。
- v1.20 三组 permissions 实测 `/P`：仅打印 `0xfffff8c4`（与 v1.19 只读产物逐位一致）、全选 `0xfffffffc`、全不勾 `0xfffff0c0`；证明 R1 重构与库映射均未改变产物。
- pypdf `decrypt` 返回 0 失败 / 1 user / 2 owner；permissions 与 random 均为空 user（`decrypt('')=1`）+ 非空 owner（`decrypt(owner)=2`）。

## 6. 遗留问题与下一版本建议（顺延 v1.21，需用户确认或授权）

1. **超大函数拆分**：`bindEvents`（约 263 行）与 `onParamChange`（约 307 行）按功能域拆分为小函数；建议先初始化 Git 并补单元测试，再做行为等价重构。
2. **状态与 DOM 模块化**：`el` 缓存、`state`/配置对象收敛为模块，减少全局可变状态。
3. **`pwa/` 源拆分与构建链**：当前离线单文件内联全部 JS/CSS；若未来需要多文件源与构建，再评估打包链（保持 file:// 可用与零外链）。
4. **permissions 详情权限明细弹窗**：在结果详情展示具体勾选的权限清单（新增 DOM/i18n，属功能增强，改变交互契约，需用户确认）。
5. **extraction/highQuality UI 解耦**：当前提取跟随复制、高清打印跟随打印（UI 仅 6 个勾选框）；若需独立勾选，需改 UI 与 `collectSecuritySettings` 契约并补 E2E，需用户确认。
6. 手机阅读器 AES-128/RC4 兼容备选仍待用户提供具体 App 名称/截图后评估（需标注弱加密风险）。

## 7. 回滚方式

- 云端：用 `pdf-watermark-tool_v1.19.0.html`（SHA `8b60b355…`）覆盖工作主文件；补丁前基线 `/tmp/v120-build/before-v120.html` 同 SHA；断言补丁 `apply-v120.py` 可在恢复基线后重放。
- 版本归档：`upgrade-versions/versions/v1.20.0/code-snapshot.tar.gz` 与 v1.19 归档均可恢复源码；v1.19.0 归档一经 record 不可变。
- Windows：`F:\我的小程序\pdf-watermark-tool\pdf-watermark-tool_v1.20.0.html` 与 `v1.20.0-reports\`（备份完成后回填 run-log 第 8 条 local_backup）。
- 不删除任何历史版本与用户原始文件；本版未做 git push、生产发布、定时任务变更或对外发消息。
