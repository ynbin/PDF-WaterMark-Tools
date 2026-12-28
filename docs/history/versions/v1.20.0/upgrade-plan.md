# v1.20.0 升级方案 —— 加密权限模型收敛与详情文案修正（行为不变的可验证重构）

- 项目：图片型PDF水印工具_离线版（离线单文件 HTML，原生 JS，内联 CSS/JS，零外链，file:// 可用）
- 基线：`pdf-watermark-tool.html` = v1.19.0，SHA-256 `8b60b355647f678ed91b7f78c7bd0349bc4942dba26c6fbce4ce1ada341b18b2`，3,404,663 字节，9344 行；与 `pdf-watermark-tool_v1.19.0.html` 完全一致。
- 版本号：**v1.20.0（MINOR）**。内部重构 + 一处可感知文案修正；项目历史手动升级一贯 minor .0，v1.19.0 已 record 不可变。
- 触发：用户在 v1.19.0 交付后回复「同意」，确认启动 v1.20.0 全量（源代码深度重构 + permissions 详情文案统一 + 加密库权限位映射评估）。

## 1. 升级主题与核心问题

v1.19.0 修正了 random 模式语义（空 user + 随机 owner + `/P` 仅打印）。本轮在不改变任何公开行为（DOM 契约、加密产物 `/P` 位、解密级别、CSV、UI 流程）的前提下，收敛加密模块重复代码、修正 permissions 模式详情文案，并把权限位映射评估固化为回归测试。

调研确认的事实（均有代码/实测依据）：

1. **加密三分支重复**：`applyPdfEncryption`（约 L5440–5484）中 open/random 共用 `readOnlyPermOptions` 模板，permissions 分支又内联重复列出 8 个权限字段与 algorithm/owner；未来新增权限字段易漏改。
2. **permissions 详情文案错误（B 项）**：`populateResultDetail`（约 L7450–7455）对所有 `encrypted && mode!=='random'` 一律显示 `detail.encryptedAes`＝「已加密（AES-256 打开密码）」。permissions 模式 user 为空、**没有打开密码**，该文案误导；需新增 `detail.encryptedPermissions`（zh/en）。
3. **权限位映射正确（C 项评估结论）**：内联库 `buildPermissions`（L2609–2624）按 PDF 标准置保留位（bits 7-8、13-32＝1），并把 8 个 `allow*` 映射到 bit3 打印 / bit4 修改 / bit5 复制 / bit6 批注 / bit9 表单 / bit10 提取 / bit11 组装 / bit12 高清打印；`computePerms`（L2785–2817）生成 AES-256 `/Perms`。v1.19 实测只读产物 `/P=0xfffff8c4`（仅 bit3+bit12 与保留位）。**库映射与产品传参均无 bug，不修改第三方库**。
   - 认知纠正：`0x40/0x80` 是 PDF 保留位（bit7/bit8，规范要求为 1），**不是** fill-forms（表单权限是 bit9=`0x100`）；只读模式下 bit9 正确为 0。
   - 产品简化（记录、不改）：permissions 模式 `allowExtraction` 跟随 `allowCopying`（collectSecuritySettings L5354），`allowHighQualityPrint` 跟随 `allowPrinting`（L5356）；UI 仅 6 个勾选框（L1384–1389），无独立高清打印/提取勾选。
4. **代码组织现状**：产品自有代码约 200 个 `function`，按功能分区注释（加密、水印、命名、历史、CSV、预览、生成、事件绑定等），整体有序；最大痛点是 `bindEvents`（约 L8774–9036，263 行）与 `onParamChange`（约 L9037–9344，307 行）两个超大函数。
5. **无 Git**：项目根无 `.git`，回滚依赖版本化 HTML 副本（v1.5.0–v1.19.0 齐全）、`upgrade-versions/` 归档与 Windows F 盘备份。

## 2. 候选方案与评分

评分维度：用户价值、可行性、回归风险（越低越好）、维护成本、可测试性、安全合规、回滚难度（越低越好）。

### 方案 A（推荐）：小步收敛型重构 + B/C 落地
- R1 抽取 `buildEncryptionOptions(security)`：统一 open/random/permissions 三分支的 algorithm、8 个权限字段与 owner 注入，显式默认值；`applyPdfEncryption` 只负责库检查与调用。产物字段集合与 `/P` 位完全等价。
- R2 抽取 `encryptionStatusKey(item)`：random→`detail.encryptedRandom`、permissions→新增 `detail.encryptedPermissions`、open-password→`detail.encryptedAes`、未加密→`detail.plain`；`populateResultDetail` 调用之。
- R3 加密模块内常量/注释收敛：`SECURITY_ALGORITHM`、`READ_ONLY_PERMISSIONS` 集中定义；纠正注释中保留位认知；**不做**全文件模式字符串替换（DOM value 契约不变，避免大面积断言补丁）。
- R4 新增 v1.20 专项 E2E：permissions 勾选矩阵 → pypdf/pikepdf 断言 `/P` 各 bit；详情文案三态；open/random 只读回归；零外链/无 pageerror/无密码持久化。
- R5 纯风格修正：本次触碰的 zh/en `security.randomLabel` 缩进对齐（2 空格→6 空格，仅空白）。
- 优点：行为不变、E2E 可验证、直接交付 B/C、为后续大重构打底、回滚简单（整文件副本）。
- 缺点：不拆分 `bindEvents`/`onParamChange` 超大函数（顺延 v1.21）。

### 方案 B：大爆炸式结构重写（否决）
- 内容：拆分 `bindEvents`/`onParamChange`、把 `el/state` 模块化、拆分 `pwa/` 源与构建链。
- 缺点：无 Git 兜底、单文件 3.4MB、闭包与初始化顺序耦合深、E2E 仅覆盖 DOM 行为不覆盖内部函数，回归风险高、工作量大、易引入静默 bug；回滚仅整文件级。
- 评分：用户价值中、可行性低、回归风险高、回滚难度高。**否决**，建议 v1.21 先初始化 Git 并补单元测试后再做。

### 方案 C：仅 B 文案 + C 测试，不做重构（部分采纳）
- 优点：风险最低；缺点：未响应「深度重构」诉求，加密三分支重复仍在。其 B/C 内容已并入方案 A，不单独成版。

**最终选择：方案 A。** 理由：在无 Git、强 E2E 契约、离线单文件约束下，以「抽取纯函数 + 行为等价 + 专项回归」的小步重构交付可验证的收敛，既回应重构诉求又不冒大爆炸重写风险；超大函数/架构模块化诚实顺延 v1.21。

## 3. 范围与非目标

### In Scope（本版本）
1. R1 加密选项构建收敛（产品加密区 L5440–5484）。
2. R2 详情加密状态解析收敛 + permissions 文案（L7450–7455 + zh/en i18n）。
3. R3 加密模块常量与注释收敛（仅产品加密区；不碰内联第三方库 L1828–3244 与 pdf.js worker）。
4. R4 v1.20 专项 E2E（permissions `/P` 矩阵 + 详情三态 + 回归）。
5. R5 触碰行的缩进/风格小修。
6. 全量回归、归档 record、全角 README、CHANGELOG/run-log/schedule-plan、snapshot、F 盘备份、present_files 交付。

### Out of Scope（顺延 v1.21，本版本不做）
- `bindEvents`/`onParamChange` 超大函数拆分、`el/state` 模块化、`pwa/` 源码拆分与构建链改造（建议先建 Git + 单元测试）。
- permissions 详情弹窗展示具体权限勾选明细（新增 DOM/i18n，属功能增强）。
- extraction↔copy、highQuality↔print 的 UI 解耦（改变交互契约与 E2E，需用户确认）。
- 修改内联第三方加密库 `@pdfsmaller/pdf-encrypt` 与 pdf.js（映射已验证正确）。
- 不创建/修改定时任务、不 git push、不生产发布、不删除用户数据、不对外发消息。

## 4. 验收标准

1. 行为不变：open-password / random / permissions / none 四模式产物与 v1.19 一致——`/P` 位、pypdf 解密级别（0/1/2）、CSV 表头与数据、详情/UI 流程、localStorage 无密码。
2. permissions 模式详情显示「权限声明 / 打开免密」语义，不再出现「打开密码」误称；random/open/none 详情文案不变。
3. 专项 E2E 全绿（含 permissions `/P` bit 矩阵）；v1.19 专项 38/38、v1.16 主回归 34/34、边界 4/4、冒烟通过；14 个内联 script 块 `node --check` 全过；零外部请求、无 pageerror。
4. 真实随机 owner 密码不进入日志/报告/run-log/归档；E2E 仅用固定假密码夹具；含明文密码的测试产物不归档。
5. 归档完整：record v1.20.0、全角 README 根目录与版本目录双写、CHANGELOG/run-log/schedule-plan 更新、`snapshot --force`、Windows F 盘备份 SHA 一致、present_files 四件。

## 5. 回滚条件与方式

- 若专项/回归出现无法在本版本内修复的失败：不 record 成功版、不覆盖 `pdf-watermark-tool_v1.19.0.html`；工作主文件从 `pdf-watermark-tool_v1.19.0.html`（SHA `8b60b355…`）复制恢复。
- 补丁为断言式（`/tmp/v120-build/apply-v120.py`，每组 old 命中数不符即中止、不写回），可重放：先 `cp before-v120.html pdf-watermark-tool.html` 再运行。
- 历史版本 v1.5.0–v1.19.0 与 F 盘备份均保留，不删除任何用户文件。

## 6. 实施步骤与文件清单

1. 基线备份：`cp pdf-watermark-tool.html /tmp/v120-build/before-v120.html`（校验 SHA=8b60b355）。
2. 编写并运行断言补丁 `apply-v120.py`（R1/R2/R3/R5），输出新 SHA/字节。
3. 编写 `/tmp/v120-build/e2e-v120-permissions-refactor.py`（复用 v1.19 夹具：Playwright + pypdf + pikepdf + reportlab）。
4. 运行专项 E2E；复制并运行 v1.19/v1.16/edge/smoke 回归（OUT 改 /tmp/v120-build）；`node --check` 14 块；零外链/无 pageerror 核查。
5. 撰写 `verification-report.md`、`implementation-notes.md`（本方案为 upgrade-plan.md）。
6. `version_store.py record v1.20.0`（--plan/--notes/--report），复制测试资产与 evidence，写全角 README 双写。
7. 更新 CHANGELOG 顶部、run-log.json（第 8 条 manual_run，`runs`/`completed_triggers` 保持 7）、schedule-plan.json（版本/last_manual/新 trigger）。
8. `snapshot --force`；Windows F 盘备份（清单 + SHA 校验）；present_files 交付 4 件并汇报。

主要改动文件（均为项目根 `pdf-watermark-tool.html`，最终另存版本化副本 `pdf-watermark-tool_v1.20.0.html`）：
- 加密区：`applyPdfEncryption` 重构为调用 `buildEncryptionOptions`；新增 `SECURITY_ALGORITHM`/`READ_ONLY_PERMISSIONS`。
- 详情区：新增 `encryptionStatusKey`；`populateResultDetail` 改用之。
- i18n：zh/en 各新增 `detail.encryptedPermissions`；修正 randomLabel 缩进。
- 测试：新增 e2e-v120 专项脚本与输出；回归脚本副本归档。

## 7. 测试计划

- 专项（v1.20）：permissions 模式三组勾选（仅打印 / 打印+复制+修改+批注+表单+组装 / 全不勾），断言空密码 `decrypt('')=1`、owner `=2`、错误密码 `=0`；pikepdf `/P` 位矩阵（bit3/4/5/6/9/10/11/12）；详情文案三态（permissions/random/open/none）；localStorage 无密码、零外链、无 pageerror。
- 回归：v1.19 random 专项 38/38、v1.16 主 E2E 34/34、edge 4/4、smoke；若 v1.16 脚本对 permissions 详情旧文案有断言，同步更新为新语义并在报告记录。
- 静态：14 个内联 script 块 `node --check`；外部 http script/link=0；工作主文件与版本化副本 SHA 一致。
- 安全：测试输出与归档扫描真实随机密码子串（应为 0 命中）；含明文密码的 `/tmp/v120-build/e2e-perm/` 产物不归档。

## 8. 风险与局限

- `/P` 为建议性权限位，可被忽略权限的编辑器/部分手机 App 绕过，离线工具无 DRM（沿用 v1.19 诚实告知）。
- 重构为行为等价抽取，E2E 覆盖 DOM 可观察行为与加密产物；内部函数拆分（v1.21）前不声称覆盖所有分支。
- 无 Git 兜底，依赖断言补丁 + 版本化副本 + F 盘备份三重回滚。
