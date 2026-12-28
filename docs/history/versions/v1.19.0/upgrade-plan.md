# v1.19.0 升级方案（Upgrade Plan）

- 版本号：v1.19.0（手动升级，非定时触发；`completed_triggers` 保持 7，`runs` 不追加）
- 基线：v1.18.0（`pdf-watermark-tool_v1.18.0.html`，SHA-256 `4560c9aecdfa4dcf3cbd1edfc4c2ec5509aa12b72ca35a11635591345c5558f7`，3,402,623 bytes）
- 触发：用户在 v1.18 交付后反馈——“随机密码 16-18 位生成 PDF 功能有误，现在打开就要求输入密码；正确需求是除了打开和打印，其他必须输入密码”。
- 主题：**随机权限密码语义修正**：random 模式由“随机打开密码（user 非空）”改为“**打开/打印免密 + 随机所有者密码（owner）限制编辑等操作**”。
- 原 v1.18 第 4 项“源代码深度重构”顺延至 **v1.20.0**，本次不做大规模重命名/拆分，避免与安全语义修复耦合。

## 1. 需求与现状分析

### 1.1 用户真实语义

- 打开 PDF：**不需要密码**，可直接查看；
- 打印：**允许**；
- 编辑、复制、批注、提取页面、文档组装等“其他操作”：在标准阅读器中**必须输入密码**（所有者/权限密码）。

### 1.2 v1.18 实现偏差

- v1.17 引入 random 模式时，把每文件随机密码作为 **user 打开密码**（`encryptPDF(bytes, randomPassword, opts)`），打开必须输入；
- v1.18 加固时 random 分支仍以 `security.randomPassword` 作为 user，并额外生成一个不记录的 owner（`readOnlyEncryptOptions.ownerPassword = generateRandomPassword()`），导致“打开即弹密码”，与用户期望不符。

### 1.3 PDF 标准对应模型

- **空 user 密码 + 非空 owner 密码 + `/P` 权限位**：阅读器用空 user 密码即可打开（内容仍由 AES-256 加密，空密码派生 user 密钥）；`/P` 声明仅允许打印，修改/复制/批注/提取/组装关闭；在尊重权限的阅读器中执行受限操作时要求 owner 密码。
- 该模型与 v1.16 已上线的 `permissions` 模式同源（`applyPdfEncryption` 已用 `encryptPDF(bytes, '', { ownerPassword, ... })`，v1.16 E2E 34/34 验证通过），内联库 `@pdfsmaller/pdf-encrypt@1.2.0` 的 `encryptPDF_AES256` 对空 user 密码正常派生 `/U` 并加密全部对象。random 模式只需复用同一调用形态，把 owner 换成每文件随机密码。

## 2. 候选方案与评分

| 方案 | 说明 | 用户价值 | 可行性 | 回归风险 | 维护成本 | 可测试性 | 回滚难度 | 结论 |
|---|---|---|---|---|---|---|---|---|
| A | random 改为空 user + 随机 owner + 仅打印 `/P`；复用现有随机生成/Map/CSV/详情管线；open-password 与 permissions 不变 | 高（直接命中需求） | 高（库已支持，permissions 已验证） | 低（仅 random 分支与文案） | 低 | 高（pypdf/pikepdf 可验 user/owner 级别与 `/P`） | 低（v1.18 副本可回滚） | **选定** |
| B | 保留两级密码：打开需 user 密码，编辑再需 owner | 中 | 中 | 中 | 中 | 中 | 中 | 否决：与“打开免密”明确要求冲突，体验冗余 |
| C | 移除独立 random 模式，并入 permissions（随机 owner + 固定仅打印） | 中 | 中 | 高（破坏 v1.17 随机 CSV/详情 UI 与 E2E） | 中 | 中 | 中 | 否决：改动面大，A 已能复用管线 |

评分维度：用户价值、可行性、回归风险、维护成本、可测试性、安全合规、回滚难度。

## 3. 本版本范围（In Scope）

1. `applyPdfEncryption` random 分支：`encryptPDF(bytes, '', { ...只读权限位, ownerPassword: security.randomPassword })`；权限位模板与 owner 注入分离。
2. open-password 分支保持 v1.18 行为：user=用户打开密码，owner=独立随机（不记录），只读+打印。
3. permissions 分支保持不变（user 空、owner=用户自设、权限按勾选）。
4. 版本号 v1.18.0 → v1.19.0（顶部显示 + 3 处运行兜底；历史分区注释保留 v1.18 字样）。
5. random 相关 UI 与中英文案：模式选项、randomLabel、randomHint、randomWarn、modeHint、security.note、exportList、详情标签；新增 `detail.encryptedRandom` 详情状态（random 模式显示“随机权限密码，打开/打印免密”）。
6. 随机密码清单 CSV 表头由“打开密码”改为“所有者权限密码（打开/打印免密，编辑需密码）”；CSV 数据行与内存 Map 机制不变。
7. 专项 E2E、回归、静态检查、归档、F 盘备份、交付。

## 4. 非目标（Out of Scope）

- 源代码深度规范化重构：顺延 **v1.20.0**（业务分区/模块地图/JSDoc/统一命名）。
- 手机端 AES-256 阅读器兼容性专项（待用户提供具体 App/现象后评估 AES-128/RC4 备选，需标注弱加密风险）。
- 在线 DRM / 强制阻止持密者另存：PDF 离线工具无法实现，仅能通过 `/P` 与水印烧录提高门槛。
- 不改动第三方加密库源码（其权限位映射偏移为 v1.18 已知遗留，列 v1.20 评估）。

## 5. 验收标准

1. random 产物 `is_encrypted=True`；pypdf `decrypt('')` 返回 1（空密码可打开）；用随机 owner 密码 `decrypt(ownerPw)` 返回 2（owner 级别）；错误非空密码返回 0。
2. 空 user 身份下 pikepdf `pdf.allow`：`print_lowres/print_highres=True`，`modify_other/extract/modify_annotation/modify_assembly=False`；owner 身份下权限全 True。
3. 标准阅读器打开 random PDF 无需密码、可打印；修改/复制/批注/提取/组装在尊重 `/P` 的阅读器中要求 owner 密码。
4. 随机密码 16–18 位、含大小写/数字/符号；仅存模块级内存 Map，可主动导出 UTF-8 BOM CSV；localStorage、结果 CSV、ZIP manifest、日志、报告均无密码。
5. open-password 模式仍需打开密码（v1.16 回归）；permissions 模式行为不变（v1.16 回归）；edge 负向与冒烟通过。
6. 14 个内联脚本块 `node --check` 全过、零外部请求、无 pageerror；产物 SHA-256 与版本化副本一致。

## 6. 已知局限（必须如实告知用户）

- `/P` 为建议性（advisory）：尊重权限的标准阅读器（Adobe Acrobat、新版 WPS、Chrome/Edge）执行；忽略权限的编辑器、部分手机 App 或专业工具可绕过，“另存为”通常不受 `/P` 限制。
- 打开免密意味着任何拿到文件者均可查看/打印（内容仍 AES-256 加密，空 user 密码由阅读器自动派生密钥解密）；owner 密码仅用于在合规阅读器中解除编辑限制。
- 随机 owner 密码不记录：不导出 CSV 则用户自己也无法在标准阅读器解除编辑限制（但不影响打开与打印）；导出的 CSV 为明文敏感文件，需妥善保管。
- 水印烧录在页面像素，可阻止普通文本选择，但不能阻止 OCR、截图、图像编辑或提取页面图像。
- 加密库 `@pdfsmaller/pdf-encrypt@1.2.0` 基础掩码强制 fill-forms/accessibility 位、后 4 个权限常量与标准位偏移；图片型 PDF 无表单字段，实际风险低，列 v1.20 评估。

## 7. 实施步骤与文件清单

- 补丁脚本：`/tmp/v119-build/apply-v119.py`（断言式替换，任一 old 命中次数不符即中止不写回；可从 `before-v119.html` 重放）。
- 目标文件：`pdf-watermark-tool.html`（工作主文件）；完成后复制为 `pdf-watermark-tool_v1.19.0.html`。
- 测试：`e2e-v119-random-owner.py`（新专项）；回归复用 v1.16 `e2e-v116.py`、`e2e-v116-edge.py`、`regression-smoke_test.py`；静态检查 `static-check.py`。
- 归档：`upgrade-versions/versions/v1.19.0/`（plan/notes/report/manifest/README/e2e/evidence/snapshot）；更新 CHANGELOG、run-log、schedule-plan、根 README；F 盘 `v1.19.0-reports/` 备份并 SHA 校验。

## 8. 回滚方式

1. 云端：用 `pdf-watermark-tool_v1.18.0.html`（SHA `4560c9ae…`）覆盖工作主文件；补丁前基线 `/tmp/v119-build/before-v119.html` 同 SHA。
2. 版本目录：`upgrade-versions/versions/v1.18.0/code-snapshot.tar.gz` 恢复。
3. Windows：`F:\我的小程序\pdf-watermark-tool\pdf-watermark-tool_v1.18.0.html` 与 `v1.18.0-reports\`。
4. v1.19.0 归档不可变；如需修正另起补丁版本，不覆盖历史。

## 9. 测试计划

- 静态检查：内联 script 块 `node --check`、外部引用计数、SHA-256。
- 专项 E2E（Playwright + Chromium + pypdf/pikepdf）：random 空 user/owner 级别、`/P` 位、CSV 表头与密码格式、零持久化、UI 文案、零外部请求、无 pageerror；open 模式冒烟。
- 回归：v1.16 open/permissions 主 E2E（34 项）、edge 负向（4 项）、冒烟（SMOKE_TEST_PASSED）。
- 说明：v1.17/v1.18 的 random 旧 E2E 基于“随机密码=打开密码”旧语义，v1.19 语义变更后其 random 断言不再适用，由 v1.19 专项 E2E 取代；v1.17/v1.18 归档脚本保留为历史证据，不要求在 v1.19 全绿。
