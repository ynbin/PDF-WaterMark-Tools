# v1.18.0 升级方案：手机端加密加固、移动浅色修复、文件名占位符修复

- 升级类型：手动升级（非定时触发；`completed_triggers` 保持 7，`runs` 不变）
- 基线：v1.17.0（`pdf-watermark-tool.html`，3,397,170 bytes，SHA-256 `b09f063e05722892276483dbb38ec666ef34ef2717437e797fbe130f194f28c5`）
- 目标产物：离线单文件 `pdf-watermark-tool.html`（file:// 零依赖、零外部请求），版本副本 `pdf-watermark-tool_v1.18.0.html`
- 日期：2026-12-06（Asia/Shanghai）

## 1. 升级主题与用户痛点

用户在手机端（昆明，移动设备）实测 v1.17 后提出 4 项：

1. **【安全 bug】加密 PDF 在手机上仍可不输密码编辑，且能“另存为没有水印的文件”。**
2. **【bug】浅色模式在手机上无效。**
3. **【优化】输出文件名占位符优化**（实测默认模板对已含 `.pdf` 的源文件产出 `xxx.pdf.pdf` 双扩展名）。
4. **【重构】按通用编写规范重新梳理源代码，让程序员能看懂、可理解。**

## 2. 现状分析与根因（已只读诊断，未改动代码）

### 2.1 加密（bug1）

- 加密库 `@pdfsmaller/pdf-encrypt@1.2.0`（内联 UMD，全局 `PDFEncrypt`）：`encryptPDF(bytes, userPassword, options)`，`ownerPassword = options.ownerPassword || userPassword`；`buildPermissions(options)` 对未显式传 `allowXxx:false` 的权限**默认全开**（PRINT/MODIFY/COPY/ANNOTATE/FILL_FORMS/EXTRACT/ASSEMBLE/PRINT_HIGH_QUALITY）。
- v1.17 业务 `applyPdfEncryption`（约 5429 行）：
  - `open-password` 分支仅传 `{ algorithm:'AES-256' }` → owner=user、`/P` 全开；
  - `random` 分支同样仅传算法 → owner=user、`/P` 全开；
  - 仅 `permissions` 分支显式传 8 个权限位。
- 因此 open/random 模式下，**任何用打开密码进入的阅读器都把该密码视为所有者，拥有全部权限**，可直接编辑/复制/另存。这是“输密码后可编辑、可另存”的直接技术原因。
- 桌面 E2E（v1.17 专项 36/36）已证明产物 `is_encrypted=True`、正确密码 code=2、错误密码 code=0、V5/R6/256，即“无密码打不开”在标准解析器下成立；手机端“完全不弹密码直接打开”若属实，最可能是微信/QQ 内置预览或老旧手机阅读器对 AES-256(V5/R6) 兼容不佳、解密失败后回退忽略加密，或测试对象为 v1.15 及以前产物（见 2.4）。
- **PDF 格式根本局限（必须诚实告知，不能承诺“绝对不可另存”）**：`/P` 权限位是**建议性（advisory）**，阅读器可忽略；“另存为”在打开授权后通常不受 `/P` 限制；水印烧录在页面像素中，持正确密码者仍可截图、打印为 PDF、提取页面图像或用忽略权限的编辑器另存。离线单文件工具不具备在线 DRM，无法阻止“持密者另存无水印副本”。可做的是：强制内容加密（无密码打不开）、收紧 `/P`（尊重权限位的标准阅读器进入只读+打印）、独立随机 owner 密码（不记录，无法在阅读器中解除限制）、强随机密码、水印抗去除与明确 UI 告知。

### 2.2 浅色模式（bug2）

- 存储 key 一致：head 早期脚本（10–21 行）硬编码 `wb-image-pdf-theme-v1`，业务常量 `THEME_STORAGE_KEY`（6590 行）同为 `wb-image-pdf-theme-v1`；`applyTheme`（6545）正确写 `data-theme`、`meta theme-color`、按钮与 localStorage；CSS 深色仅 `:root[data-theme="dark"]`（659 行起），无 `prefers-color-scheme` CSS 媒体查询覆盖。
- 缺陷点：
  1. 全站 CSS **缺少 `color-scheme` 声明**，手机浏览器（尤其国产内核/微信 X5/UC/QQ）可能对表单控件、滚动条乃至页面背景做强制深色反色，`data-theme=light` 也可能被浏览器层干扰；
  2. head 早期脚本在“无保存偏好”时**跟随系统 `prefers-color-scheme: dark`**，手机系统深色时首屏即为深色，与“浅色为主视觉、用户期望浅色”不一致；
  3. 主题按钮位于 `.header-top` flex 换行容器（1192 行），移动端未隐藏（`.btn` 移动 `min-height:42px`），但缺少专门的移动端按钮排布兜底。
- 第三方浏览器“强制深色”属浏览器层行为，网页只能通过 `color-scheme` 声明尽量规避，无法 100% 控制；需在报告与 README 说明并给出手机自测指引。

### 2.3 占位符（bug3）

- `nameContextForItem`（5926 行）：`base`=含扩展名全名（`sample-a.pdf`），`name`=不含扩展名主名，`ext`=无点扩展名（`pdf`），但 `original: base`（**`{original}` 被定义为含扩展名全名**）。
- 默认模板 `NAME_DEFAULT_PDF_TEMPLATE = '{original}.pdf'`（5867 行），故 `sample-a.pdf` → `sample-a.pdf.pdf`。
- `renderNameTemplate`（5897 行）末尾兜底仅在“结果不以 `.pdf` 结尾”时去尾补扩展名；`sample-a.pdf.pdf` 已以 `.pdf` 结尾，重复扩展名被保留。
- 另发现：预设 `index: '{index:03d}_{name}.pdf'`（5775 行）使用 `{index:03d}` 格式，而替换正则 `/\{([a-zA-Z]+)(?::\d+)?\}/g` 不支持 `03d` 中的字母 `d`，该占位符会原样残留（序号格式未真正实现）。
- `{ext}` 当前替换为**无点** `pdf`，与“扩展名”直觉（`.pdf`）不一致；UI 提示（1398 行 / `name.pdfHint`）未说明各占位符语义与重复扩展名处理。

### 2.4 版本历史澄清（bug1 背景）

- 加密功能自 **v1.16.0** 才引入（v1.16 AES-256 + 权限声明 + SHA-256；v1.17 每文件随机密码）。**v1.5.0–v1.15.0 从未写入 PDF 加密代码**，因此“今天测 v1.15 发现 PDF 未加密”是版本历史的正常现象，不是 v1.15 回归；已归档历史版本不可覆盖/删除，统一在最新 v1.18 修复加固，CHANGELOG/README 明确说明。

### 2.5 代码重构（bug4）

- 项目根**不存在 `pwa/` 源码工程，也无 `build_offline.py`/`verify_offline_run.py`**；v1.6–v1.17 均直接补丁维护这一个离线单文件（9393 行 / 3,397,170 bytes，含 14 个内联第三方库块：pdf.js、pdf-lib、pdf-encrypt、XLSX、html2canvas、MiniZip 等）。业务主块约 4941–9393 行（约 4450 行）。
- “按通用规范重新生成文件”在本项目长期铁律（离线单文件、file:// 零依赖、present_files 交付版本化 HTML、17 版回归网）下有三种形态，见候选评估。

## 3. 候选方案与评分

评分维度：用户价值、可行性、回归风险（越低越好）、维护成本、可测试性、安全合规、回滚难度（越低越好）。

| 候选 | 内容 | 用户价值 | 可行性 | 回归风险 | 维护成本 | 可测试性 | 安全合规 | 回滚难度 | 结论 |
|---|---|---|---|---|---|---|---|---|---|
| A（选定） | 单文件内**精准断言式补丁**修复 bug1/2/3：加密 `/P` 收紧 + 独立随机 owner + 手机兼容/局限说明；`color-scheme` + 默认浅色 + 移动按钮；占位符语义/去重/`{index:03d}`；完整 E2E 与回归。**代码深度重构拆 v1.19** | 高（直接解决手机痛点） | 高（锚点明确、有回归网） | 低（小步补丁、可重放） | 低 | 高（Playwright+pikepdf） | 高（不引入弱算法、密码零持久化） | 低（恢复 before-v118.html / v1.17 副本） | **采用** |
| B | 本版同时对约 4450 行业务代码做分区/JSDoc/统一命名/死代码清理（不改外部行为） | 中（可读性） | 中（体量大、上下文/时间成本高） | 高（大面积改动与安全修复耦合，易引入回归） | 中（后续维护更清晰） | 中（行为不变靠 E2E 兜底，但改动面大） | 中 | 中（diff 巨大） | 否决：与安全修复同版耦合、回归风险高，按技能“单版本一个连贯主题、范围膨胀拆分”移入 v1.19 |
| C | 拆成 HTML/CSS/JS 多文件源码工程 + 构建脚本回单文件 | 中（工程规范） | 中低（需新建构建链、验证 file:// 与内联库） | 高（交付形态改变、构建产物需重新验证） | 高（长期维护构建链） | 中 | 中 | 高（形态切换） | 否决：与 17 版离线单文件交付铁律及手机端 present_files 接收方式存在张力，投入大；若用户后续明确要求再单独立项 |

**最终选择 A**：本版主题聚焦“手机端可用性与安全加固 + 占位符修复”，安全优先级最高；第 4 项代码规范化重构作为 **v1.19.0** 独立版本（业务代码分区、模块地图、JSDoc、统一命名与错误处理，第三方压缩库块保持原样），在 v1.18 交付汇报中明确排期，不擅自开始。

## 4. 本版本范围

### 4.1 In Scope（v1.18.0）

1. **加密加固（bug1）**
   - `open-password` 与 `random` 模式统一传入只读权限策略：`allowPrinting=true`、`allowHighQualityPrint=true`，其余 `allowModifying/Copying/Annotating/FillingForms/Extraction/Assembly=false`。
   - 两种模式均生成**独立随机 owner 密码**（复用 `generateRandomPassword`，16–18 位四类字符），仅作为本次 `encryptPDF` 调用的局部 `ownerPassword`，**不写入 `randomPwStore`、CSV、localStorage、ZIP manifest、run-log、报告或控制台**；user 密码（open 模式用户自设 / random 模式随机）用于打开。
   - `permissions` 高级模式保持 v1.16 行为（用户自设 owner + 勾选权限），不破坏。
   - UI：新增 `security.mobileHint`（手机阅读器兼容 + PDF 权限 advisory/持密者另存局限）；更新 `security.note`（收紧权限、独立 owner 不保存、手机兼容）与 `security.modeHint`（准确描述）；zh/en 与 HTML 静态 fallback 同步。
   - 测试：pikepdf 审计 `/V /R /L /P /O /U`、空密码/错误密码拒绝、user 密码可开、`pdf.allow` 权限位断言、permissions 模式显式权限回归、CSV 无 owner 列。
2. **移动浅色（bug2）**
   - `:root{color-scheme:light}`、`:root[data-theme="dark"]{color-scheme:dark}`；`html/body` 背景兜底。
   - head 早期脚本无保存偏好时**默认 light**（不再跟随系统深色）；有保存值仍优先。
   - 移动端 `.header-top` 按钮排布兜底（flex、最小宽度、42px 触控高度）。
   - Playwright 移动视口（390×844、is_mobile、`color_scheme=dark`）验证首屏浅色、切换、刷新持久化、localStorage 异常降级、`color-scheme` 计算值；桌面视口回归。
3. **占位符（bug3）**
   - `nameContextForItem`：`{original}` 改为主名（不含扩展名，与 `{name}` 同义）；`{ext}` 改为含点小写（`.pdf`/`.jpg`）。
   - `renderNameTemplate`：支持 `{index:03d}`/`{index:3}` 格式；末尾规范化改为“折叠重复扩展名 + 未以目标扩展名结尾时去除末尾任意扩展名后补 `.pdf/.zip`”，长度截断保留目标扩展名。
   - 更新 `name.pdfHint`（zh/en）与 HTML 提示，说明占位符语义、`{index:03d}` 与自动去重。
   - E2E 矩阵：pdf/jpg/png/大写扩展名、`{original}.pdf`/`{name}.pdf`/`{name}{ext}`/`{name}_{date}.pdf`/`{index:03d}_{name}.pdf`、预览表与真实下载文件名一致、ZIP 模板不受影响。
4. **版本与归档**：运行版本号统一 v1.18.0（顶部显示 1、运行兜底 3）；CHANGELOG/INDEX/run-log/schedule-plan/根 README/全角 README 更新；version_store record + snapshot；Windows F 盘备份；present_files 交付。

### 4.2 Out of Scope（拆到后续版本）

- **bug4 代码深度重构 → v1.19.0**：业务主块分区/模块地图/JSDoc/统一命名/死代码与重复逻辑清理；第三方内联库块不重写；独立 E2E 回归。
- 不新增 RC4/AES-128 弱兼容加密选项（安全优先；若用户反馈老旧手机确实无法打开 AES-256，再在 v1.19+ 评估“兼容模式”并显著标注风险）。
- 不回溯修改 v1.5–v1.15 历史归档 HTML（禁止覆盖历史版本）；不创建/修改定时任务；不 git push/公开发布/删除数据/对外发消息。
- 不实现在线 DRM、不承诺“持密者绝对无法另存”（PDF 格式与离线工具的客观局限）。

## 5. 验收标准

1. 加密产物：pypdf `is_encrypted=True`；空密码与错误密码 `decrypt=0`；正确 user 密码 code∈{1,2}；AES-256 V5/R6/L256；open/random 模式 `/P` 中 modify/copy/annotate/fill/extract/assemble 位为 0、print 位为 1；`/O≠/U`（独立 owner 派生）；permissions 模式显式允许的位仍置 1。
2. 随机 owner 密码不出现在 localStorage、结果 CSV、密码清单 CSV、ZIP manifest、run-log、版本报告与控制台；random 模式既有 36 项回归通过。
3. 移动视口（系统深色模拟）首屏 `data-theme=light`、body 背景为浅色；点按钮可切深/切浅；刷新后保持；localStorage 抛异常时当次切换仍生效；`color-scheme` 计算值正确；桌面切换正常。
4. 占位符：`sample-a.pdf` + 默认模板输出 `sample-a.pdf`（无 `.pdf.pdf`）；`photo.jpg`/`PHOTO.PNG` 输出 `photo.pdf`/`PHOTO.pdf`；`{index:03d}` 正确补零；预览表与真实下载文件名一致；ZIP 名无重复扩展名。
5. 全部内联 script 块 `node --check` 通过；零外部请求、无 pageerror；v1.17 random、v1.16、edge、smoke 回归通过（行为有意变更项以 v1.18 专项为准并在报告说明）。
6. 版本归档完整（plan/notes/report/manifest/snapshot/测试证据/全角 README），run-log 手动升级第 6 条且 `completed_triggers=7`、`runs=7` 不变；F 盘备份 SHA 一致；present_files 交付。

## 6. 实施步骤与文件清单

1. 备份基线：`/tmp/v118-build/before-v118.html`（= v1.17 SHA），复制 v1.17 回归脚本到 `/tmp/v118-build/regression/`。
2. 编写断言式补丁 `/tmp/v118-build/apply-v118.py`（每组 old 必须命中预期次数，否则中止不写回），修改工作主文件 `pdf-watermark-tool.html`。
3. 静态检查：提取全部内联 script 块 `node --check`；核对版本字面量与外部引用。
4. 编写并运行专项 E2E：`e2e-v118-security.py`、`e2e-v118-naming.py`、`e2e-v118-theme.py`；运行 v1.17/v1.16/edge/smoke 回归，输出留存 `/tmp/v118-build/`。
5. 测试通过后复制版本副本 `pdf-watermark-tool_v1.18.0.html`（与主文件 SHA 一致）。
6. 撰写 `implementation-notes.md`、`verification-report.md`、全角 `readme-（v1.18.0）.md`；复制测试脚本/输出/补丁到 `upgrade-versions/versions/v1.18.0/evidence/`。
7. `version_store.py record v1.18.0` + `snapshot --force`；更新 `CHANGELOG.md`、`upgrade-versions/run-log.json`、根 `schedule-plan.json`、根 `README.md`。
8. 切换 Windows `MYREMOTEPC` 做 F 盘备份与 `Get-FileHash` 校验；`present_files` 交付 HTML/README/报告/实施记录。

## 7. 测试计划

- 静态：14 个内联 script 块 `node --check`；外部 script/link 计数为 0；版本号核对。
- 专项：security（pikepdf/pypdf 权限与密码矩阵）、naming（占位符矩阵 + 真实下载）、theme（移动/桌面视口 + 持久化 + 降级）。
- 回归：v1.17 random 36 项、v1.16 34 项、v1.16 edge 4 项、v1.15 smoke；全部留存输出。
- 不伪造结果；失败先定位根因修复，不删测试、不跳过检查。

## 8. 回滚方式

- 代码回滚：用 `/tmp/v118-build/before-v118.html`（或项目内 `pdf-watermark-tool_v1.17.0.html`）覆盖工作主文件即可恢复 v1.17.0；版本副本 `pdf-watermark-tool_v1.18.0.html` 为独立归档，不影响 v1.17 文件。
- 归档回滚：`upgrade-versions/versions/v1.18.0/` 为不可变新增目录，可保留或删除（不影响 v1.17 及以前）；`versions.json`/`CHANGELOG.md`/`run-log.json`/`schedule-plan.json` 若需回退，按 v1.17 归档内容恢复对应字段（手动升级不改动 `completed_triggers`/`runs`）。
- F 盘备份为新增 `v1.18.0-reports/` 与 v1.18 HTML/README，不覆盖 v1.17 备份目录。

## 9. 风险与遗留

- 手机端“完全免密打开”无法在 vm 用真实手机复现：本版以标准加密字典审计 + 权限加固 + 兼容指引覆盖；若用户后续提供具体 App 与现象，再针对性兼容（如 AES-128/RC4 备选）。
- `/P` 权限位 advisory、持密者另存/截图/打印无法被离线工具阻止：已在 UI 与 README 明确，避免过度承诺。
- 手机浏览器强制深色属浏览器层：`color-scheme` 可缓解但不能保证所有国产内核完全一致；报告附手机自测步骤。
- v1.19 代码重构为独立版本，本版不做大规模重命名/拆分，避免与安全修复耦合。
