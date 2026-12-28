# 图片型PDF水印工具_离线版 v1.25.0 升级方案

- 基线：v1.24.0（工作主文件 `pdf-watermark-tool.html`，SHA-256 `47b79fb944efe554c92e3fa2f0dc4184aac79049f3b1fe4e701e3259e745f15a`，3,452,077 B；与 `pdf-watermark-tool_v1.24.0.html` 同 SHA，完整未损坏）。
- 日期：2026-12-09（Asia/Shanghai）23:12 启动（23:00 窗口）。
- 触发：第二个 7 天周期第 4 次定时触发（cycle-local=4，全局 trigger_number=11）；以最新成功版本 v1.24.0 为基线，不回退、不覆盖历史版本。
- 主题：**NAS/受限环境适配、批量失败可诊断、移动拍照导入与 i18n 质量门禁增强包**（组合实施评分最优 5 个方案 A/Z/Y/C/S，强相关项合并为同一版本主题，逐项可运行、可验证）。
- 与 NAS 人工排查支线的关系：问题③（http 明文下默认 AES 加密生成失败）的前端根因修复对应本版 A；问题②（网页只能选客户端目录）的零后端前端引导对应本版 Z（方案 B）；两项根治性改造不在本定时 HTML 版本范围，仍待用户授权 SSH 只读核查与部署确认，本版不登录 NAS、不重打包、不部署。

## 1. 目标与范围

### 1.1 必做（In Scope，5 个入选方案，按总分排序）

1. **A 非安全上下文加密自动降级 + 前置可读提示**（健壮/安全兼容，94 分）
   - 现状核实（已实测）：NAS 以 `http://192.168.1.3:8766` 明文访问时，`window.isSecureContext===false` 且 `window.crypto.subtle===undefined`；v1.21 起 `#pdfSecurityMode` 默认 `random`（AES-256，依赖 `crypto.subtle` 做 SHA-256/密钥派生），生成时 `processFileItem` 在 `security.mode!=='none'` 分支调用 `applyPdfEncryption` → `encryptPDF_AES256`/`sha256Hex` 抛 `Cannot read properties of undefined (reading 'digest')`，结果行失败。云端用非 loopback http 托管复现：默认 random 成功 0/失败 1，手动切 none 成功 1/失败 0。
   - 加密模式**不持久化**（ripgrep 确认 `pdfSecurityMode` 无任何 `.value=` 回填，启动由 HTML `selected` 决定），因此守卫只需在启动时运行时强制，不写回偏好，安全上下文下行为与 v1.24 完全一致。
   - 实现：
     - 新增 `isWebCryptoSecure()`：`window.isSecureContext !== false && !!(window.crypto && window.crypto.subtle)`。
     - 新增 `applyInsecureContextGuard()`：安全上下文（file://、localhost、https）下不干预、不显示提示、不禁用选项；非安全上下文（http://NAS-IP）下：①将 `open-password/permissions/random` 三个依赖 WebCrypto 的 `<option>` 设 `disabled`；②强制 `el.pdfSecurityMode.value='none'` 并调用 `updateSecurityFields()` 隐藏密码/权限字段；③显示新增提示条 `#insecureContextHint`（复用 `.random-pw-warn` 警示样式与 CSS 变量），说明 http 明文禁用本地加密、已自动切「不加密」、如需 AES 请用 https/localhost、文件仍本地不上传。
     - `validateSecuritySettings()` 增加双保险：非安全上下文且模式非 none 时返回友好错误（正常 UI 已禁用，仅防脚本篡改）。
     - 启动序列在 `initSecurityFields();` 之后调用 `applyInsecureContextGuard();`（该函数内 select/字段已就绪）。
   - 不削弱安全：仅在浏览器客观不支持 WebCrypto 的环境降级到 none 并明确告知，绝不「加密失败冒充成功」；安全上下文（含 file:// 双击、localhost、https）加密能力与 v1.24 完全一致，v1.16/v1.19/v1.20 加密回归兜底。
   - zh/en 文案同步；E2E 用非 loopback http 与 file:// 双环境对照。

2. **Z NAS/局域网取文件前端引导（SMB/File Station 折叠帮助）**（体验/部署兼容，91 分）
   - 现状核实：浏览器文件选择器受沙箱限制只能选运行浏览器设备的文件，`#fileInput/#folderInput` 与 `webkitRelativePath` 均为客户端路径；内置 pdfwm-httpd 为纯静态服务、无 NAS 文件系统 API，故网页无法直接浏览 NAS 目录（问题②架构缺口）。
   - 在 `#dropzone` 内、粘贴提示之后新增原生 `<details class="nas-help-details">`「在 NAS / 局域网服务器上选择文件？」：
     - 说明浏览器沙箱限制（非工具缺陷），文件仍在本机浏览器处理、不上传；
     - 方式一 SMB：资源管理器地址栏输入 `\\<NAS-IP>\<共享名>`（示例 `\\192.168.1.3\Public`，IP/共享名按实际替换），在「选择文件」对话框进入该网络盘选择；
     - 方式二 File Station：登录 QTS File Station 下载到本机后再导入；
     - 说明本离线单文件版不含服务端目录接口，不夸大本版能力。
   - 纯静态 HTML + 原生 details 折叠，无 JS 逻辑、零外部请求；zh/en 文案同步；少量 CSS 复用既有变量。

3. **Y zh/en i18n 键一致性与引用完整性静态检查**（可测试/可维护，88 分）
   - 现状核实：i18n 为 `var DICT = { zh:{...}, en:{...} }`（约 L3407 起），`t(key,vars)` 取 `DICT[current][key]` 并回退 `DICT.zh`（L4363）；每版新增 zh/en 键，历史上靠人工同步，缺键时英文/中文用户会看到 key 原文。
   - 在 v1.25 静态检查脚本 `static-check.py` 中新增 i18n 门禁：
     - 括号配对截取 `DICT` 对象，分别解析 `zh`/`en` 顶层键集合，断言**键集合完全一致**（差集为空）；
     - 提取 HTML 中 `data-i18n`/`data-i18n-aria`/`data-i18n-placeholder`/`data-i18n-title` 等属性键，以及 JS 中 `tr('key'`/`tr("key"` 字面量键，断言均存在于 `DICT.zh`（动态拼接键列入显式白名单并在报告说明）；
     - 若首跑发现历史缺口，在本版补齐 zh/en 对应文案（小范围产品修复），不伪造通过；若确属动态键，加入白名单并记录原因。
   - 纯测试基建，不改产品运行时行为；纳入 `=== STATIC CHECK PASS ===` 判定。

4. **C 批次失败原因分类汇总 + 一键复制全部失败诊断**（健壮/批量效率，85 分）
   - 现状核实：`state.results` 失败项含 `ok:false/error/sourceName/name`；`renderResults()`（L8691）已渲染每行 `.result-fail` 与单项 `.copy-error-btn`（L8797-8804，`copyErrorDiagnostic` L8638），`el.resultSummary` 已有 ok/fail/skip 计数（L8815），但批次结束后无集中的失败分类与一键聚合复制。
   - 新增结果区失败汇总容器 `#failureSummary`（默认 hidden）：
     - `renderFailureSummary()`：仅在 `!state.running` 且存在失败项时显示；按归一化友好错误信息（`retranslateError(item.error)`）分组，每组显示「错误信息 ×N」与涉及的源文件名（截断、title 全文）；无失败或运行中隐藏。
     - 「复制全部失败诊断」按钮 `#copyAllFailuresBtn`：`buildAllFailuresDiagnostic()` 拼接版本号、ISO 时间、每个失败项的序号/源文件/输出名/错误信息（复用 `buildErrorDiagnostic` 的脱敏原则，不含密码/文件内容/Cookie/token），经 `copyTextToClipboard` 复制并 `setStatus` 反馈。
     - 在 `renderResults()` 末尾（`el.results.hidden=false` 之后）调用，运行中增量渲染时因 `state.running` 为真而隐藏，避免半成品。
   - 不改变成功/失败主流程与既有单项复制、失败重试（v1.15）；zh/en 文案同步；E2E 用损坏 PDF 稳定触发失败并断言汇总与复制内容。

5. **S 手机拍照/相册快捷导入入口**（移动体验/创意效率，84 分）
   - 现状核实：`#fileInput`（L1258）多选、`#folderInput`（L1260）文件夹；`el.fileInput.change`（L9543）直接 `addFiles(e.target.files)`。手机现场拍摄纸质文件加水印缺少专门入口（需在系统选择器里找相机）。
   - 在 `.choose-row` 新增 `#chooseCameraBtn`（移动端/触屏显示，桌面隐藏）与隐藏 `<input type="file" id="cameraInput" accept="image/*" capture="environment">`；点击触发 `cameraInput.click()`，change 复用 `addFiles`（与 fileInput 同一处理，`e.target.value=''` 复位）。
   - 显示策略 CSS：`#chooseCameraBtn{display:none}`，`@media (max-width:820px),(pointer:coarse){#chooseCameraBtn{display:inline-flex}}`；不影响桌面布局与既有文件/文件夹按钮。
   - zh/en 文案（`btn.chooseCamera`）与 aria-label；E2E 桌面视口断言隐藏、移动视口断言可见且 `capture` 属性存在，并用 Playwright filechooser + setInputFiles 验证可进入文件列表。

### 1.2 配套测试债（不占 5 方案名额，轻量评估）

- **M 协作式取消确定性 pending 慢夹具 E2E（v1.22–v1.24 连续顺延）**：smoke 取消段（1200ms 慢夹具 + 协作式停止）已真实覆盖；独立 pending 夹具存在悬挂/稳定性风险，本轮继续以 smoke 取消段为证据，不强行引入不稳定夹具；若专项 E2E 有余量可尝试，不稳定则如实顺延 v1.26，不伪造通过。

### 1.3 不做（Out of Scope，避免扩散）

- 不做问题②根治方案 A（pdfwm-httpd 只读 NAS 目录 API + 前端 NAS 选择器，需改 C 源码/重编译/重打包/安全评审/部署授权）；本版 Z 仅为零后端引导。
- 不做 L 存储可用性探测与早期持久化裸写加固（79 分落选：新偏好已普遍 try/catch，早期 WM/NAME/HISTORY 裸写加固触碰启动回填、回归面中，顺延）。
- 不做 J 整包配置浏览器内多套方案库（78 分落选：需扩展 collect/applyConfig schema 覆盖加密/页范围/元数据等新偏好并新增方案库 CRUD UI，单版本范围偏大，顺延）。
- 不做 H 统一 :focus-visible 焦点环（79 分落选：v1.22/v1.23 已密集增强 ARIA/焦点陷阱/结果区语义，增量小，顺延）；不做 T 密码显隐切换（78 分落选：触碰加密表单，v1.20 41 项回归成本高，顺延）。
- 不做 D 统一纸张 A4/Letter 与水印坐标百分比安全区（69 分，触碰栅格化/水印绘制核心，版式回归风险高）；不做 V 多层水印叠加（68 分，同上且工作量大）。
- 不改变 AES-256/权限位/随机 owner 密码底层实现（v1.16/v1.19/v1.20 回归兜底）；本版本不新增任何密码持久化。
- 不修改 `upgrade-versions/` 下任何历史版本目录；全量回归脚本仅在 `/tmp/v125-regression/` 副本适配版本号与输出目录。
- 不创建/修改定时任务、不 git push、不生产/公开发布、不删除用户原始文件、不支付、不改凭据、不对外发送。

## 2. 候选发散与统一评分（12 项，权重合计 100）

评分维度与权重：用户价值 25、可行性 20、低回归风险 15（风险越低分越高）、低维护成本 10、可测试性 10、安全合规 10、易回滚 5、工作量收益 5（风险/成本/难度类按越低越好计分）。

| # | 候选 | 类型 | 用户25 | 可行20 | 低风险15 | 低维护10 | 可测试10 | 安全10 | 易回滚5 | 工作量5 | 总分 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 非安全上下文加密自动降级 + 前置可读提示（NAS 问题③） | 健壮/安全兼容 | 23 | 19 | 14 | 9 | 10 | 10 | 5 | 4 | **94** | 入选 |
| Z | NAS/局域网取文件前端引导（SMB/File Station，NAS 问题②方案B） | 体验/部署兼容 | 18 | 19 | 15 | 10 | 9 | 10 | 5 | 5 | **91** | 入选 |
| Y | zh/en i18n 键一致性与引用完整性静态检查 | 可测试/可维护 | 13 | 20 | 15 | 10 | 10 | 10 | 5 | 5 | **88** | 入选 |
| C | 批次失败原因分类汇总 + 一键复制全部诊断 | 健壮/批量效率 | 18 | 18 | 13 | 8 | 9 | 10 | 5 | 4 | **85** | 入选 |
| S | 手机拍照/相册快捷导入（capture） | 移动体验/创意效率 | 15 | 19 | 14 | 9 | 8 | 10 | 5 | 4 | **84** | 入选 |
| L | 本地存储可用性探测 + 早期持久化裸写加固 + 内存模式提示 | 健壮/可维护 | 15 | 17 | 12 | 8 | 9 | 10 | 5 | 3 | 79 | 落选：新偏好已普遍 try/catch，早期裸写加固触碰启动回填、回归面中，顺延 |
| H | 统一 :focus-visible 焦点可见性与键盘可达性 | 无障碍/体验 | 11 | 18 | 14 | 9 | 8 | 10 | 5 | 4 | 79 | 落选：v1.22/v1.23 已密集增强 ARIA/焦点/结果语义，增量小，顺延 |
| J | 整包配置浏览器内多套命名方案库（保存/切换/删除） | 效率/创意 | 17 | 16 | 11 | 7 | 9 | 10 | 5 | 3 | 78 | 落选：需扩展 collect/applyConfig schema 与方案库 UI，范围偏大，顺延 |
| T | 加密密码输入显隐切换（眼睛按钮） | 安全体验 | 12 | 18 | 12 | 9 | 8 | 10 | 5 | 4 | 78 | 落选：触碰加密表单，v1.20 41 项回归成本高，顺延 |
| M | 协作式取消确定性 pending 慢夹具 E2E（测试债） | 可测试性 | 8 | 14 | 14 | 9 | 10 | 10 | 5 | 3 | 73 | 落选功能名额；smoke 取消段已覆盖，继续顺延 v1.26 |
| D | 统一纸张 A4/Letter 与水印坐标百分比安全区自适应 | 实用/版式 | 16 | 13 | 10 | 7 | 7 | 10 | 4 | 2 | 69 | 落选：触碰栅格化/水印绘制核心，版式回归风险高、工作量大 |
| V | 多层水印叠加（主水印 + 页眉/页脚） | 创意/实用 | 18 | 12 | 9 | 6 | 7 | 10 | 4 | 2 | 68 | 落选：同触碰水印绘制核心，单版本范围失控，顺延 |

> 剔除（不列为候选，避免凑数）：水印透明度/角度/布局/平铺/预设（v1.6/v1.22/v1.23 已具备）、失败单项诊断复制（v1.9/v1.24 已有）、失败自动重试（v1.15）、完成通知/ETA/暂停/拖拽/勾选 ZIP/快捷键/历史统计/指纹/扁平化（均已具备）、CSV 导出与扩展字段（v1.8/v1.13/v1.17）、配置文件导入导出（v1.8）、系统主题跟随（与 v1.18 默认浅色决策冲突）、ZIP 加密（既有安全边界）、网页直选 NAS 目录（需后端，超单文件约束，见 Z 与问题②根治说明）。

入选组合说明：A/Z 同属「NAS/受限部署环境适配」子主题（A 修加密可用性、Z 补取文件引导），C 属「批量排障可诊断」，S 属「移动输入效率」，Y 属「质量门禁基建」；全部为纯前端/静态检查、单文件离线、可 file:// 与非 loopback http E2E 验证，不触碰 AES-256/权限位/随机 owner 底层。

## 3. 精确改动设计（实施时以唯一字符串断言补丁，禁止裸替换）

> 行号以 Read/Grep（ripgrep，按 `\n`）为准；Python `splitlines()` 对特殊 Unicode 分隔符有行号偏移，禁止用其行号定位。补丁脚本 `evidence/apply-v125.py` 记录每组 old 命中数，任一不符即整体不写回（事务保护）。

- P01 版本号：主文件内 `v1.24.0` 共 9 处（CSS 注释 L1197、`#appVersion` L1233、元数据注释 L4979、3 处 fallback `'v1.24.0'` L6643/L8633/L8702/L8748 中实际 4 处、偏好注释 L8549、全局异常注释 L8741）全部替换为 `v1.25.0`（期望命中 9，实施时以 `count` 复核）；`v1.23.0` 仅保留 L1185 CSS 历史注释 1 处；`v1.22.0` 残留 0。
- P02 A 守卫函数：在 `initSecurityFields` 之前/之后新增 `isWebCryptoSecure()` 与 `applyInsecureContextGuard()`；`el` 缓存新增 `insecureContextHint`；启动序列 `initSecurityFields();` 后插入 `applyInsecureContextGuard();`；`validateSecuritySettings` 开头加非安全上下文双保险。
- P03 A 提示条 HTML：加密方式 `<label>` 内或 `#pdfSecurityMode` 所在字段后新增 `<p id="insecureContextHint" class="random-pw-warn" hidden></p>`（复用警示样式）。
- P04 Z NAS 帮助 HTML：`#dropzone` 内粘贴提示 `<p class="drop-sub" data-i18n="drop.paste">` 之后插入 `<details class="nas-help-details">`（summary + 3 段/有序列表，全部 `data-i18n`）。
- P05 S 拍照 HTML：`.choose-row` 内 `#chooseFolderBtn` 后加 `#chooseCameraBtn`；`#folderInput` 后加 `#cameraInput`（`accept="image/*" capture="environment" hidden`）。
- P06 C 失败汇总 HTML：结果区 `#resultSummary`/`#resultStats` 附近新增 `#failureSummary`（标题 + `#failureSummaryList` + `#copyAllFailuresBtn`），默认 hidden。
- P07 C 渲染与复制 JS：新增 `renderFailureSummary()`、`buildAllFailuresDiagnostic()`；`renderResults()` 末尾调用 `renderFailureSummary()`；`#copyAllFailuresBtn` 事件绑定（bindEvents）。
- P08 S 事件 JS：`el` 缓存加 `chooseCameraBtn/cameraInput`；bindEvents 绑定点击触发与 change 复用 `addFiles`。
- P09 CSS：新增 `.nas-help-details`、`#chooseCameraBtn` 显隐媒体查询、`#failureSummary` 分组样式（全部使用既有 CSS 变量 `--sheet/--rule/--ink/--seal/--paper`，深色模式自动适配）。
- P10 i18n：zh/en 同步新增 `security.insecureContextHint/security.insecureContextBlocked`、`nasHelp.*`、`btn.chooseCamera/camera.aria`、`failure.*`、`status.failuresCopied` 等键，键集合一致（Y 门禁）。
- P11 静态检查：新建 `static-check.py`（沿用 v1.24 的 14 块 node --check、零外链、符号检查、版本号检查），新增 i18n zh/en 键集合与引用完整性检查；符号清单加入 A/Z/C/S/Y 关键符号。
- P12 归档：record 后更新全角 README、INDEX、CHANGELOG、根 README、run-log、schedule-plan、code-snapshot；F 盘备份。

## 4. 验收标准

### 4.1 专项 E2E `e2e-v125-nas-failure-camera-i18n.py`（Playwright + Chromium）

1. **V 版本/离线**：`#appVersion==='v1.25.0'`；零真实外部 http(s) 请求；无意外 pageerror。
2. **A 加密降级（双环境）**：
   - file://（安全上下文）：`window.isSecureContext===true`；`#pdfSecurityMode` 的 random 选项未 disabled、默认仍选中 random（v1.21 行为不回归）；`#insecureContextHint` hidden。
   - 非 loopback http（`python3 -m http.server` 绑定 0.0.0.0，用 vm 非 loopback IP 访问，复刻 NAS http 环境）：`isSecureContext===false`；open-password/permissions/random 三 option 均 disabled；`select.value==='none'`；`#insecureContextHint` 可见且含「不加密」语义；上传 reportlab 3 页 PDF 生成成功（结果行成功、无 digest 报错）。
3. **Z NAS 引导**：`details.nas-help-details` 存在；summary 与正文含 SMB（`\\` 与 `Public`/共享）与 File Station 关键文案；无外部请求；details 可展开/折叠。
4. **C 失败汇总**：上传损坏 PDF（内容非 PDF）走 none 生成，结果行出现 `.result-fail`；`#failureSummary` 可见且列出失败文件名与分组；点「复制全部失败诊断」后剪贴板文本含 `v1.25.0` 与失败源文件名（grant clipboard 权限）；无失败时 `#failureSummary` hidden。
5. **S 拍照入口**：桌面视口（1280×800, pointer:fine）`#chooseCameraBtn` 计算样式 `display:none`；移动视口（390×844, hasTouch）可见；`#cameraInput` 含 `capture` 属性；点击触发 filechooser，setInputFiles 一张 PNG 后 `#fileList .file-item` 数量 +1。
6. **Y i18n**：静态检查脚本通过（zh/en 键集合一致、HTML/tr 引用键存在）；E2E 切换 zh/en 后 A/Z/C/S 新增文案均非 key 原文（无 `nasHelp.`/`failure.` 等裸露键）。

### 4.2 全量回归（/tmp 副本适配，不改 upgrade-versions 历史归档）

- 静态：全部内联 `<script>` 块 `node --check` 通过；零外部 http(s) script/link；HTMLParser 静态检查；版本号 v1.25.0≥8、残留 v1.24.0=0、v1.23.0 仅 1 处 CSS 历史注释。
- smoke（v1.21 脚本副本，版本断言改 v1.25.0，取消段沿用）、edge 4/4、v1.16 主回归 34/34、v1.19 38/38、v1.20 41/41；加密夹具 `/tmp/pdf-encrypt-check/sample-text.pdf` 若跨天丢失用 reportlab 重建（仅测试夹具，非产品改动）。
- 重点：file:// 安全上下文下默认 random 加密生成仍成功（A 守卫不误伤），v1.16/v1.19/v1.20 加密回归全绿。

### 4.3 安全与隐私红线

- 单文件 HTML、原生 JS、CSS/JS/图标内联、file:// 双击可用、文件不上传、默认零外部网络依赖。
- A 降级仅在浏览器客观不支持 WebCrypto 的非安全上下文触发，不删除/弱化安全上下文加密能力；不新增密码持久化；E2E 显式 none 或安全上下文夹具，不打印真实随机密码。
- C 诊断文本不含文件内容/密码/Cookie/token（random 密码仅存内存 `randomPwStore`，聚合诊断不读取）。
- Z 仅静态引导，不发起任何网络请求、不内置 NAS 凭据。
- 不创建/修改定时任务、不 git push、不生产/公开发布、不删除用户原始文件、不支付、不改凭据、不对外发送；日志/报告/README 不含密码/Cookie/token。

## 5. 回滚与归档

- 回滚：用 `pdf-watermark-tool_v1.24.0.html`（SHA `47b79fb9…`）覆盖 `pdf-watermark-tool.html` 即可回到 v1.24.0；本版新增偏好键（若有）均为纯偏好，旧版本忽略，无数据库/服务端迁移。
- 归档：`upgrade-versions/versions/v1.25.0/`（upgrade-plan.md、implementation-notes.md、verification-report.md、manifest.json、全角 `readme-（v1.25.0）.md`、专项 E2E 脚本与输出、static-check 脚本与输出、evidence/apply-v125.py、regression/、code-snapshot.tar.gz）；根目录双写 `pdf-watermark-tool_v1.25.0.html` 与 `readme-（v1.25.0）.md`；更新 INDEX.md、CHANGELOG.md、根 README.md、run-log.json、schedule-plan.json；F 盘 `F:\我的小程序\pdf-watermark-tool` 备份并哈希校验。
