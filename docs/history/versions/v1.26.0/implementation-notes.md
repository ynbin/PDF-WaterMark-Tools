# v1.26.0 实施记录（implementation-notes）

- 版本：v1.26.0（MINOR，向后兼容）
- 触发：第二周期第 5 次定时触发（cycle-local=5，全局 trigger_number=12），2026-12-10 23:00 窗口，23:05 启动。
- 基线：v1.25.0 工作主文件 `pdf-watermark-tool.html`，SHA-256 `7583c137a0dfc2def72896268980a983855e8f04e380424928ad19e7ba9f18bb`，3,464,748 B；补丁前干净副本 `/tmp/v126-build/before-v126.html`（SHA 一致）。
- 最终产物：`pdf-watermark-tool.html` 3,488,595 B，SHA-256 `640264ab538a68fbd1abafc0f71ad734d1d787e7a313b0cd991a93bc19c0af23`；版本化副本 `pdf-watermark-tool_v1.26.0.html` 同 SHA。

## 1. 候选发散与入选

本轮共发散 **14 个互不重复候选**（覆盖实用功能、体验/创意效率、健壮性/可测试性/可维护性、数据可移植、移动体验、无障碍、测试债等类型），按统一权重评分（用户价值 25、可行性 20、低回归风险 15、低维护 10、可测试 10、安全合规 10、易回滚 5、工作量收益 5；风险/成本/难度类越低越好）。

| 排名 | 候选 | 总分 | 结论 |
|---|---|---|---|
| 1 | C 手动重试失败项接入自动重试（复用 WithAutoRetry，开关默认行为不变） | 92 | 入选 |
| 2 | E 浏览器运行环境自检/兼容性诊断面板（只读、file:// 与非 loopback http 双环境可测） | 89 | 入选 |
| 3 | B 运行历史 JSON 导出/导入备份（合并去重、上限 20、不覆盖当前） | 88 | 入选 |
| 4 | S 生成期间屏幕常亮 Screen Wake Lock（特性检测+静默降级+结束释放） | 84 | 入选 |
| 5 | W 结果详情上一条/下一条导航（按钮+键盘，边界禁用） | 83 | 入选 |
| 6 | N 配置导入预览确认+错误分类+字段级校验 | 75 | 落选（触碰 applyConfig 核心、改交互，顺延） |
| 7 | X 队列批量清理已成功源文件 | 74 | 落选（触碰队列状态、误删失败源风险，顺延） |
| 7 | H 全局焦点环/图标可访问名/skip-link 无障碍包 | 74 | 落选（审计确认已具备，增量过小，避免凑数） |
| 9 | L 统一 safeStorage 封装+早期裸写收口 | 73 | 落选（触碰启动回填，顺延） |
| 10 | A 导入阶段 PDF 页数/负载预检 | 72 | 落选（触碰 addFiles 异步解析，卡顿风险） |
| 10 | M 协作式取消确定性 pending 慢夹具 E2E（测试债） | 72 | 落选（独立夹具悬挂/稳定性风险，smoke 取消段已覆盖，顺延 v1.27） |
| 12 | D 统一纸张 A4/Letter 与水印坐标安全区 | 69 | 落选（触碰栅格化/绘制核心，版式回归高风险） |
| 13 | V 多层水印叠加 | 68 | 落选（同触碰绘制核心、范围失控） |
| 14 | F ZIP 打包进度/防重复反馈 | 64 | 落选（当前刻意同步打包，改异步有下载时序回归风险） |

第一替补为 N（75 分）：若任一入选方案在实施中确认无法安全完成，按评分顺位替换并在方案/报告记录原因、评分与影响。本轮 5 个入选方案均安全完成，未触发替换。

## 2. 精确改动与实施顺序

采用两个事务补丁脚本（每组 old 唯一字符串断言、命中数不符即整体不写回），外加一个版本号修复脚本：

- `evidence/apply-v126-1-html.py`（11 组）：P01 版本号、P05 E 入口按钮与自检弹窗、P04 B 历史导出/导入按钮与隐藏 file input、P06 W 详情导航组、P07 CSS、P04/P06/P05 el 缓存、P08 zh/en i18n 各 45 键。
- `evidence/apply-v126-2-js.py`（7 组）：B1 C 手动重试调用替换、B2 S 接入 updateRunState、B3 W openResultDetail 末尾刷新导航、B4 bindEvents 绑定（B/E/W + E 焦点陷阱）、B5 详情 ArrowLeft/Right 键盘分支、B6 Esc 关闭自检弹窗、B7 集中新增 B/S/E/W 函数块。
- `evidence/fix-v126-version.py`：修复 P01 替换计数缺陷（见 §4 偏差）。

### 2.1 C 手动重试接入自动重试（92）

- 事实：主流程 `generate()` 经 `processFileItemWithAutoRetry()`（`maxAttempts = isAutoRetryEnabled()?3:1`，开关关时 `attempt===maxAttempts` 立即 break，等价单次 `processFileItem`）；手动重试 `retryFailed()` 原直接调用 `processFileItem`，未接入自动重试（根 README 已知限制记载）。
- 改动：`retryFailed()` 循环内唯一一处 `await processFileItem(item, k, batchStamp, opts, usedOut, desiredName, conflictStrategy)` 替换为 `await processFileItemWithAutoRetry(...)`，参数完全一致。
- 安全性：`#autoRetryFailed` 默认关闭（全新 context 无 localStorage），关闭时函数内 `maxAttempts=1` 且首次失败即 break，与原单次调用逐位等价；开启时最多 3 次、退避 600/1200ms，复用既有 `waitIfPaused`/`state.cancelRequested` 协作式取消，`lastResult.autoRetries` 写入结果并由详情 `#detailAutoRetries` 展示。未改失败判定、冲突策略、ZIP 重建、历史记录与取消/暂停语义。

### 2.2 E 浏览器运行环境自检面板（89）

- 新增入口 `#envCheckBtn`（config-row，运行历史按钮之后）与弹窗 `#envCheckModal`（复用 `.modal-overlay/.modal-dialog`，`role="dialog" aria-modal="true"`），主体 `#envCheckList`。
- `collectEnvChecks()` 纯只读检测 11 项：安全上下文、WebCrypto、localStorage 读写探针（随机 key 写→读→立即删除）、剪贴板、Screen Wake Lock、Notification、pdfjsLib、OfflineDL 下载能力、FileReader/URL/TextEncoder 基础 API、运行环境（移动/桌面、DPR、documentElement.lang）、网络与隐私声明（零外部请求、文件不上传）。
- `renderEnvCheck()` 用 DOM API（createElement/textContent）构建列表，状态色复用 `--verified/--caution/--seal`，不拼接 HTML、不依赖 escapeHtml；`openEnvCheck()` 每次打开重新检测，`closeEnvCheck()` 关闭；绑定关闭按钮、遮罩点击、Esc；`initModalFocusTrap(el.envCheckModal)` 纳入焦点陷阱（幂等）。
- 不读取用户文件内容、不读取/输出密码/Cookie/token，不发起网络请求，不修改偏好。

### 2.3 B 运行历史 JSON 导出/导入（88）

- 历史面板头部新增 `#exportHistoryBtn`/`#importHistoryBtn`，面板后新增隐藏 `<input type="file" id="historyInput" accept="application/json,.json">`。
- `exportRunHistory()` 组装 `{app, kind:'run-history', schema:1, exportedAt, history:state.history}`，`JSON.stringify(null,2)` 后复用 `downloadTextFile('run-history_<stamp>.json', ...)`；历史记录字段仅摘要（id/时间/version/trigger/ok/total/failed/skipped/cancelled/bytes/durationMs/zipName），**不含密码/文件内容**。
- `importHistoryFile(file)`：FileReader→JSON.parse（失败给 `history.importError`）→兼容数组或 `{history:[]}`→`normalizeHistoryRecord` 白名单规范化（数值兜底、时间字段、缺失 id 补随机）→与当前 `state.history` 按 id 合并去重（同 id 导入项覆盖）→按 finishedAt/startedAt 倒序→`slice(0,20)`→`persistRunHistory()`+`renderRunHistory()`+状态反馈；空数组/无有效项给 `history.importEmpty` 且不覆盖当前。导入为数据合并，不执行 JSON 内任何代码。

### 2.4 S 生成期间屏幕常亮（84）

- 新增模块状态 `wakeLockSentinel` 与 `acquireScreenWakeLock()/releaseScreenWakeLock()/syncScreenWakeLock()`：特性检测 `navigator.wakeLock`，`request('screen')` 成功保存 sentinel 并监听 `release` 置空，异常 try/catch 静默；`syncScreenWakeLock()` 按 `state.running` 获取/释放，幂等。
- 接入点：`updateRunState()` 末尾 `updateBeforeUnloadGuard()` 前调用 `syncScreenWakeLock()`；generate 开始/结束、retryFailed 开始/结束均调用 updateRunState，故两条生成路径都覆盖（开始获取、结束/取消/失败释放）。
- 监听 `visibilitychange`，页面重新可见且仍在运行且无 sentinel 时重获（系统切后台会自动 release）；不持久化、不申请敏感权限、不发起网络请求；不支持的浏览器静默降级，生成主流程不受影响。

### 2.5 W 结果详情上一条/下一条导航（83）

- 详情弹窗 modal-head 标题后新增导航组 `#detailPrevBtn`、`#detailNavLabel`（`aria-live="polite"`）、`#detailNextBtn`。
- `getDetailNavItems()` 返回 `state.results` 中 `r.uid && !r.skipped` 的序列；`updateDetailNav()` 依据 `state.detailResult.uid` 定位下标，更新 `i/total` 标签与 prev/next 的 disabled（首条禁 prev、末条禁 next，不循环）；`navigateDetail(delta)` 越界直接 return，否则 `openResultDetail(items[next].uid, null)`；`openResultDetail()` 末尾调用 `updateDetailNav()`。
- 键盘：document keydown 在详情弹窗可见且非输入态时拦截 ArrowLeft/Right，`preventDefault()` 并导航；Esc 关闭详情沿用既有分支。按钮点击与键盘均可用；关闭详情后下次打开重新计算。

### 2.6 界面与 i18n

- 新增少量 CSS（`.history-head` 换行 gap、`.detail-nav/.detail-nav-label`、`.env-check-*` 状态色与移动端适配），全部使用既有 CSS 变量，深色模式自动适配，无外部字体/图片。
- zh/en 各新增 45 个键（472→517），键集合完全一致；所有新增可见文案走 `tr()`/`data-i18n`，静态门禁零缺失。

## 3. 验证与证据（详见 verification-report.md）

- 静态检查 `static-check.py` PASS：14 个内联 script 块 `node --check` 全过；真实标签零外部 http(s) 引用；77 个关键符号齐全；版本号 v1.26.0=13、残留 v1.25.0=0/v1.24.0=0、v1.23.0 仅 1 处 CSS 历史注释、v1.22.0=0；i18n zh=en=517、html=234/tr=185/I18n.t=22 共 429 引用 missing=0，`preflight.` 动态前缀白名单 6 键支撑。
- 专项 E2E `e2e-v126-retry-history-wakelock-env-detailnav.py` **39/39 PASS**（V3、C4、B8、S4、E7、W7、Y4）。
- 全量回归 7 脚本全部 EXIT=0：smoke `SMOKE_TEST_PASSED`、edge 4/4、v1.16 34/34、v1.19 38/38、v1.20 41/41、v1.24 32/32、v1.25 31/31。

## 4. 实施偏差与修复（真实记录）

1. **P01 版本号替换计数缺陷（产品代码已正确修复）**：`apply-v126-1-html.py` 的通用 `rep()` 断言 `v1.25.0` 命中 11 处，但内部 `s.replace(old,new,1)` 第三参为替换上限 1，导致仅替换第 1 处，静态检查首跑报 `v1.26.0 count too low: 3`、`v1.25.0 residual 10`。经逐处上下文核查，残留 10 处均为应滚动的当前版本标识（1 处 `#appVersion`、5 处版本 fallback、4 处区块注释，符合 v1.25 发布时全局滚动惯例），随后用 `fix-v126-version.py` 全局替换 10 处，复跑静态检查 PASS（v1.26.0=13、残留 0）。该缺陷仅存在于一次性补丁脚本，最终产品文件正确。
2. **专项 E2E 首轮 30/34（测试脚本问题，非产品缺陷）**：
   - C 组失败行详情选择器误用后代关系 `#resultList .result-fail .js-result-detail`；实际失败行是 `.result-row` 内含兄弟节点 `span.result-fail` 与 `button.js-result-detail`，改为 `#resultList .result-row:has(.result-fail) .js-result-detail`。
   - E/W 组 `wait_for_selector('#x[hidden]')` 默认等待 visible 导致超时，改为 `state='hidden'`。
   - C-on 组初始在主流程前就开启开关，会让主流程也重试；调整为“先关开关制造确定性失败→失败后再开开关→点手动重试”，隔离验证手动重试路径。修复后 39/39。
3. E 自检渲染最初考虑 `escapeHtml`，核实无该依赖后改为 DOM API 文本节点，更安全；运行环境项不依赖 `I18n.lang()`，改用 `document.documentElement.lang || navigator.language`。

## 5. 范围控制与安全红线

- 未改 AES-256/权限位/随机 owner 密码底层（v1.16/v1.19/v1.20 回归全过）；B 历史导出不含密码；E 只读检测不读文件内容/密码/Cookie；S 不持久化、不申请敏感权限。
- 单文件 HTML、原生 JS、CSS/JS/图标内联、file:// 双击可用、零外部网络依赖、文件不上传；未引入服务端/账号/付费 API/构建步骤。
- 未创建/修改定时任务、未 git push、未生产/公开发布、未删除用户原始文件、未支付、未改凭据、未对外发送消息；日志/报告/README/run-log 不含密码/Cookie/token。
- 未登录 NAS；NAS 三问题（应用中心卸载、网页选 NAS 目录、NAS 生成失败）仍等用户授权，与本定时版本解耦。
- M 协作式取消 pending 慢夹具 E2E 继续顺延 v1.27（本轮 smoke 取消段已覆盖）；N/X/H/L/A/F/D/V 落选理由见 upgrade-plan.md。

## 6. 遗留与回滚

- 遗留：headless Chromium 无真实 Wake Lock 硬件，S 以 `add_init_script` mock 验证 request/release 调用时序，并以不支持环境验证静默降级生成成功；非 loopback http 自检对照使用动态探测的 link-local/内网 IPv4（不硬编码）。
- 回滚：用 `pdf-watermark-tool_v1.25.0.html`（SHA `7583c137…`）覆盖 `pdf-watermark-tool.html` 即可回到 v1.25.0；本版新增偏好键均为纯前端偏好，旧版忽略；B 导入仅写入既有 `wb-image-pdf-run-history-v1` 键（字段为超集），无服务端/数据库迁移。
