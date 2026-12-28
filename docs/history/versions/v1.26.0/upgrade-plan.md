# 图片型PDF水印工具_离线版 v1.26.0 升级方案

- 基线：v1.25.0（工作主文件 `pdf-watermark-tool.html`，SHA-256 `7583c137a0dfc2def72896268980a983855e8f04e380424928ad19e7ba9f18bb`，3,464,748 B；与 `pdf-watermark-tool_v1.25.0.html` 同 SHA，完整未损坏；补丁前干净副本 `/tmp/v126-build/before-v126.html`）。
- 日期：2026-12-10（Asia/Shanghai）23:00 窗口，23:05 启动。
- 触发：第二个 7 天周期第 5 次定时触发（cycle-local=5，全局 trigger_number=12）；以最新成功版本 v1.25.0 为基线，不回退、不覆盖历史版本。
- 主题：**批量重试一致性、浏览器环境自检、运行历史备份、移动生成常亮与结果详情导航增强包**（组合实施评分最优 5 个方案 C/E/B/S/W，逐项可运行、可验证）。
- 与 NAS 人工主线的关系：本轮不登录 NAS、不重打包、不做部署变更；E 环境自检面板为纯前端只读能力检测，可在 NAS `http://192.168.1.3:8766` 等受限环境帮助用户自助判断安全上下文/WebCrypto/存储/剪贴板等状态。

## 1. 目标与范围

### 1.1 必做（In Scope，5 个入选方案，按总分排序）

1. **C 手动重试失败项接入自动重试（复用主流程成熟函数，开关默认行为不变）**（健壮/批量一致性，92 分）
   - 现状核实（代码事实）：主流程 `generate()`（约 L9280）调用 `processFileItemWithAutoRetry()`（L9162，`maxAttempts = isAutoRetryEnabled()?3:1`，开关关时 `attempt===maxAttempts` 立即 break，等价单次 `processFileItem`）；而手动重试 `retryFailed()` 在 L9423 直接调用 `processFileItem(...)`，**未接入自动重试**。根 README「已知限制」明确记载“自动重试仅接入开始生成主流程，手动重试失败项不自动重试”。
   - 实现：将 `retryFailed()` 循环内 L9423 的 `await processFileItem(item, k, batchStamp, opts, usedOut, desiredName, conflictStrategy)` 替换为 `await processFileItemWithAutoRetry(item, k, batchStamp, opts, usedOut, desiredName, conflictStrategy)`（参数完全一致，第 8 参可选不传）。
   - 行为安全：`#autoRetryFailed` 默认关闭（`state.autoRetryFailed=false`，启动从 `wb-image-pdf-auto-retry-v1` 读取，L10367-10370）；关闭时函数内 `maxAttempts=1` 且 L9174 命中 `attempt===maxAttempts` 立即退出，与原单次调用逐位等价；开启时最多 3 次指数退避（600ms、1200ms），复用既有 `waitIfPaused`/`state.cancelRequested` 协作式取消，`lastResult.autoRetries` 写入结果并在详情“自动重试”行展示（`populateResultDetail` L8123-8125 已支持）。
   - 不改变失败判定、冲突策略、ZIP 重建、历史记录（`recordRunHistory('retry',...)` 不变）与取消/暂停语义。
   - 验证：开关关时手动重试确定性失败夹具行为不回归（不产生额外重试、无 `autoRetries`）；开关开时确定性失败（越界页范围）最多 3 次尝试，结果带 `autoRetries=2`；无 pageerror。

2. **E 浏览器运行环境自检 / 兼容性诊断面板（纯只读、零上传）**（健壮/可测试/排障，89 分）
   - 现状核实：产品内无环境自检函数/面板（业务区 grep `selfCheck/envCheck/diagnosticPanel/兼容性检测` 0 命中）；现有 `queueHealth`（队列体检，L7984，检查待处理文件/页数/重复）与 `globalErrorGuard`（全局异常兜底，v1.24）、`failureSummary`（批次失败聚合，v1.25）均不检测浏览器能力。
   - 实现：
     - 入口：配置行 `config-row`（L1574-1581，“导出配置/导入配置/恢复全部默认/运行历史”）在 `#historyBtn` 后新增 `#envCheckBtn`（`btn btn-secondary`，`data-i18n="env.open"`）。
     - 弹窗：新增 `#envCheckModal.modal-overlay`（复用 `modal-overlay/modal-dialog` 样式与 `role="dialog" aria-modal="true"`），头部标题 `#envCheckTitle` + 关闭 `#envCheckClose`，主体 `<ul id="envCheckList" class="env-check-list">`。
     - 检测项（`collectEnvChecks()`，全部只读、try/catch 包裹，单项异常不影响其它项）：
       1. 安全上下文 `window.isSecureContext`（file://、localhost、https 为 ok；非 loopback http 为 warn，提示 AES/WebCrypto 受限并已由 v1.25 A 自动降级）；
       2. WebCrypto `window.crypto && window.crypto.subtle`（ok/warn）；
       3. 本地存储 `localStorage` 读写探针（随机 key `wb-env-probe-<ts>` 写入→读回→立即 `removeItem`，ok/warn，隐私模式/配额异常给建议）；
       4. 剪贴板 `navigator.clipboard && navigator.clipboard.writeText`（ok/warn，提示需用户手势/https）；
       5. 屏幕常亮 `navigator.wakeLock`（ok/warn，不支持时 S 方案静默降级）；
       6. 完成通知 `window.Notification`（ok/warn/denied，复用 v1.15 通知降级说明）；
       7. PDF 解析库 `window.pdfjsLib`（ok/bad，缺失提示刷新/文件损坏）；
       8. 本地下载/Blob 能力 `window.OfflineDL && window.OfflineDL.bytesToBlobUrl`（ok/bad）；
       9. 基础 API：`FileReader`、`URL.createObjectURL`、`TextEncoder`（ok/bad）；
       10. 运行环境：移动/桌面（`matchMedia('(pointer:coarse)')`/UA）、设备像素比 `window.devicePixelRatio`、语言 `window.I18n.lang()`；
       11. 网络依赖声明：本工具零外部请求（静态检查已保证），面板以信息项展示“文件不上传、无外部网络依赖”。
     - 渲染 `renderEnvCheck()`：每项一行（状态圆点/图标 + 名称 + 状态文案 + 建议），状态用既有 CSS 变量 `--verified`（ok）、`--caution`（warn）、`--seal`（bad）；`openEnvCheck()` 每次打开重新检测（反映当前环境），`closeEnvCheck()` 关闭；绑定关闭按钮、遮罩点击、Esc（在现有 Escape 处理器 L10258 分支中新增 `#envCheckModal` 关闭分支）；纳入 `initModalFocusTrap`（bindEvents L9714 已对静态 modal 统一处理，新 modal 为静态 DOM，自动纳入）。
   - 安全：不读取用户文件内容、不读取/输出密码/Cookie/token；存储探针写后即删；不发起任何网络请求；不修改任何偏好。
   - 验证：file:// 打开面板断言关键项（安全上下文/WebCrypto/存储/pdfjs/OfflineDL）渲染且无 pageerror；非 loopback http 托管断言安全上下文项为 warn；关闭/Esc/遮罩可用；zh/en 文案无裸键。

3. **B 运行历史 JSON 导出 / 导入备份（合并去重、上限 20、不覆盖当前）**（数据可移植/健壮，88 分）
   - 现状核实：`state.history` 由 `loadRunHistory()`（L6621，try/catch、数组校验、slice 20）、`persistRunHistory()`（L6632，try/catch 静默降级）、`recordRunHistory()`（L6638，字段仅 id/时间/version/trigger/ok/total/failed/skipped/cancelled/bytes/durationMs/zipName，**不含密码**）维护；历史面板 L1683-1690 仅有“清空历史”（`clearRunHistory` L6755 已有 `window.confirm` 保护），**无导出/导入**；v1.8 配置 JSON 导出（`collectConfig` L6856）覆盖水印/命名/模板/语言/DPI，与运行历史数据域不同，不重复。
   - 实现：
     - HTML：`history-head`（L1684-1687）在 `#clearHistoryBtn` 前新增 `#exportHistoryBtn`、`#importHistoryBtn`（`btn btn-secondary btn-small`）；`</section>`（L1690）后新增 `<input type="file" id="historyInput" accept="application/json,.json" hidden>`。
     - el 缓存新增 `exportHistoryBtn/importHistoryBtn/historyInput`。
     - `exportRunHistory()`：组装 `{ app:'image-pdf-watermark-tool', kind:'run-history', schema:1, exportedAt:new Date().toISOString(), history: state.history }`，`JSON.stringify(...,null,2)`，复用 `downloadTextFile('run-history_<stamp>.json', json, 'application/json;charset=utf-8')`（L6835），成功/失败 `setStatus` 反馈。
     - `importHistoryFile(file)`：FileReader 读文本 → `JSON.parse`（失败给 `history.importError` 友好提示）→ 校验 `Array.isArray(data.history)`（兼容直接传数组）→ 逐条规范化（仅保留白名单字段、数值兜底、时间字段校验、`id` 缺失补 `h<ts>-<rand>`）→ 与当前 `state.history` 按 `id` 去重合并（同 id 以导入项覆盖），按 `finishedAt||startedAt` 倒序排序，`slice(0,20)` → `state.history=merged`、`persistRunHistory()`、`renderRunHistory()`、`setStatus('history.imported',{n})`；空数组/无有效项给警告且不覆盖当前。
     - 导入为**合并**而非替换，避免误操作清空本机历史；不执行 JSON 内任何代码（仅数据）；不涉及密码。
     - bindEvents 在 L9891 后绑定导出点击、导入点击触发 `historyInput.click()`、input change 调 `importHistoryFile` 并复位 `value=''`。
   - 验证：预置 `wb-image-pdf-run-history-v1` 两条历史后刷新，点导出监听 download 断言 JSON 含 `kind=run-history` 与记录；导入构造 JSON（2 条，含 1 条与现有同 id 重复）断言合并去重、上限与列表渲染；损坏 JSON/非数组断言错误提示且原历史不变；zh/en 文案完整。

4. **S 生成期间屏幕常亮（Screen Wake Lock，特性检测 + 静默降级 + 结束释放）**（移动体验/创意效率，84 分）
   - 现状核实：业务区 `wakeLock` 0 命中；移动大 PDF 生成耗时，自动锁屏会中断（README 已知移动 WebView 超时建议转图片，常亮为互补体验）；v1.15 完成通知依赖授权，Wake Lock 无需授权弹窗。
   - 实现：
     - 模块状态 `var wakeLockSentinel=null;`；`acquireScreenWakeLock()`：`if(!navigator.wakeLock || wakeLockSentinel) return;` 否则 `navigator.wakeLock.request('screen')` 成功后保存 sentinel 并监听 `release` 事件置空，异常 try/catch 静默；`releaseScreenWakeLock()`：存在则 `sentinel.release()`（try/catch）并置空；`syncScreenWakeLock()`：`if(state.running) acquireScreenWakeLock(); else releaseScreenWakeLock();`。
     - 接入点：`updateRunState()`（L7374-7416，generate 开始 L9237 与结束 L9314、retryFailed 开始 L9384 与结束 L9462 均调用）末尾 `updateBeforeUnloadGuard();` 前调用 `syncScreenWakeLock();`，保证开始获取、结束/取消/失败释放，且幂等（进度刷新重复调用不重复 request）。
     - 可选健壮性：监听 `document.addEventListener('visibilitychange', ...)`，页面重新可见且 `state.running && !wakeLockSentinel` 时重新 acquire（系统在切后台时会自动 release）；仅在支持时注册。
     - 不持久化、不申请敏感权限、不发起网络请求；不支持的浏览器（含部分 headless/旧 WebView）静默降级，生成主流程不受影响。
   - 验证：Playwright `addInitScript` mock `navigator.wakeLock`（request 返回带 `addEventListener('release')` 的 sentinel 并记录调用），file:// 生成一个小 PDF（none 加密）断言生成中 `request('screen')` 被调用、结束后 `release()` 被调用；不 mock 的环境断言无 pageerror 且生成成功（降级路径）；取消生成后也释放。

5. **W 结果详情上一条 / 下一条导航（按钮 + 键盘 ←/→，边界禁用）**（体验/效率，83 分）
   - 现状核实：`openResultDetail(uid,trigger)`（L8152）仅打开单条，`populateResultDetail()`（L8116）填充；grep 无 `detailPrev/Next`；批量查看多个结果需反复关闭/点开。
   - 实现：
     - HTML：`modal-head`（L1694-1697）标题后新增导航组 `<span class="detail-nav"><button id="detailPrevBtn" class="btn btn-secondary btn-small" data-i18n="detail.prev">上一条</button><span id="detailNavLabel" class="detail-nav-label" aria-live="polite"></span><button id="detailNextBtn" ... data-i18n="detail.next">下一条</button></span>`。
     - el 缓存新增 `detailPrevBtn/detailNextBtn/detailNavLabel`。
     - `getDetailNavItems()`：返回 `state.results.filter(function(r){return r && r.uid && !r.skipped;})`（与结果列表可打开详情的条目一致；跳过项不参与导航）。
     - `updateDetailNav()`：取当前 `state.detailResult.uid` 在序列中的下标 idx；更新 `#detailNavLabel` 为 `i/total`（`tr('detail.navLabel',{i,total})`）；`detailPrevBtn.disabled = idx<=0`、`detailNextBtn.disabled = idx<0 || idx>=total-1`；无序列时两键禁用、label 空。
     - `navigateDetail(delta)`：计算新下标，越界直接 return；`openResultDetail(items[newIdx].uid, null)`（复用既有填充/焦点/遮罩逻辑；`openResultDetail` 末尾调用 `updateDetailNav()`）。
     - 事件：bindEvents 绑定 prev/next 点击；现有 document keydown 处理器（L10258 Escape 分支之前）新增：仅当 `#resultDetailModal` 未 hidden 且 `e.key==='ArrowLeft'/'ArrowRight'` 时 `preventDefault()` 并 `navigateDetail(-1/+1)`（详情弹窗无输入框，不与 typing 分支冲突；pdfViewer/imgViewer 打开时详情 modal 被遮罩遮挡不会同时操作，且其 Arrow 分支在更上方，稳妥起见详情分支置于最前并判断详情 modal 可见）。
     - 不循环（首/末条禁用），避免误跳；关闭详情后状态重置（`closeResultDetail` 无需改，下次 open 重新计算）。
   - 验证：生成 3 个成功 PDF，打开第 1 条详情断言 label `1/3`、prev disabled；点 next / 按 ArrowRight 切换到第 2 条（`#detailSourceName` 变化、label `2/3`）；末条 next disabled；ArrowLeft 回退；Esc 关闭仍正常；zh/en 文案无裸键。

### 1.2 配套测试债（不占 5 方案名额，轻量评估）

- **M 协作式取消确定性 pending 慢夹具 E2E（v1.22–v1.25 连续顺延）**：本轮继续以 smoke 取消段（1200ms 慢夹具 + 协作式停止）为证据；独立 pending 夹具存在悬挂/稳定性风险，不强行引入，如实顺延 v1.27，不伪造通过。

### 1.3 不做（Out of Scope，避免扩散）

- 不做 N 配置导入预览/字段级校验（75 分落选：触碰 `applyConfig/collectConfig` 核心、改变“选文件即导入”交互，单版本名额已满，顺延）。
- 不做 X 队列批量清理已成功源文件（74 分落选：触碰 `state.files/selectedFiles` 与渲染、需严格关联 sourceId→result，回归面中，顺延）。
- 不做 H 全局焦点环/图标命名/skip-link 无障碍包（74 分落选：审计确认已有 7 条 `:focus-visible` 规则、图标按钮可访问名缺失 0、body 已含 skip link，增量过小，避免凑数；仅在 W/E 新控件上复用既有焦点样式与 aria）。
- 不做 L 统一 safeStorage 封装与早期裸写收口（73 分落选：触碰启动回填，回归面中，顺延）；不做 A 导入阶段 PDF 页数负载预检（72 分，触碰核心 addFiles 异步解析，卡顿风险，顺延）；不做 F ZIP 打包进度（64 分，当前刻意同步打包，改异步有下载时序回归风险）；不做 D 纸张安全区（69）/V 多层水印（68，触碰水印绘制核心，版式回归高风险）。
- 不改变 AES-256/权限位/随机 owner 密码底层（v1.16/v1.19/v1.20 回归兜底）；不新增任何密码持久化；B 历史导出不含密码。
- 不修改 `upgrade-versions/` 下任何历史版本目录；全量回归脚本仅在 `/tmp/v126-regression/` 副本适配版本号与输出目录。
- 不创建/修改定时任务、不 git push、不生产/公开发布、不删除用户原始文件、不支付、不改凭据、不对外发送。

## 2. 候选发散与统一评分（14 项，权重合计 100）

评分维度与权重：用户价值 25、可行性 20、低回归风险 15（风险越低分越高）、低维护成本 10、可测试性 10、安全合规 10、易回滚 5、工作量收益 5（风险/成本/难度类按越低越好计分）。

| # | 候选 | 类型 | 用户25 | 可行20 | 低风险15 | 低维护10 | 可测试10 | 安全10 | 易回滚5 | 工作量5 | 总分 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C | 手动重试失败项接入自动重试（复用 WithAutoRetry，开关默认不变） | 健壮/批量一致性 | 22 | 19 | 14 | 9 | 9 | 10 | 5 | 4 | **92** | 入选 |
| E | 浏览器运行环境自检/兼容性诊断面板（只读、双环境可测） | 健壮/排障/可测试 | 20 | 18 | 14 | 8 | 10 | 10 | 5 | 4 | **89** | 入选 |
| B | 运行历史 JSON 导出/导入备份（合并去重、上限 20） | 数据可移植/健壮 | 20 | 18 | 13 | 8 | 10 | 10 | 5 | 4 | **88** | 入选 |
| S | 生成期间屏幕常亮 Wake Lock（特性检测+降级+释放） | 移动体验/创意效率 | 17 | 17 | 14 | 9 | 8 | 10 | 5 | 4 | **84** | 入选 |
| W | 结果详情上一条/下一条导航（按钮+键盘，边界禁用） | 体验/效率 | 15 | 18 | 13 | 9 | 9 | 10 | 5 | 4 | **83** | 入选 |
| N | 配置导入预览确认 + 错误分类 + 字段级校验 | 健壮/可维护 | 15 | 16 | 11 | 7 | 9 | 10 | 4 | 3 | 75 | 落选：触碰 applyConfig 核心、改交互，顺延 |
| X | 队列批量清理已成功源文件（保留失败便于重试，不删磁盘/结果） | 批量效率/健壮 | 16 | 15 | 11 | 7 | 9 | 9 | 4 | 3 | 74 | 落选：触碰队列状态、回归面中，顺延 |
| H | 全局 :focus-visible 焦点环 + 图标可访问名审计 + skip link | 无障碍/体验 | 8 | 18 | 14 | 9 | 6 | 10 | 5 | 4 | 74 | 落选：审计确认已具备，增量过小 |
| L | 统一 safeStorage 封装 + 早期裸写收口 + 存储不可用提示 | 健壮/可维护 | 14 | 15 | 10 | 8 | 9 | 10 | 4 | 3 | 73 | 落选：触碰启动回填，顺延 |
| A | 导入阶段 PDF 页数/渲染负载预检 + 移动 DPI 建议 | 健壮/移动 | 16 | 14 | 10 | 7 | 8 | 10 | 4 | 3 | 72 | 落选：触碰 addFiles 异步解析，卡顿风险 |
| M | 协作式取消确定性 pending 慢夹具 E2E（测试债） | 可测试性 | 8 | 13 | 14 | 9 | 10 | 10 | 5 | 3 | 72 | 落选：稳定性风险，smoke 已覆盖，顺延 v1.27 |
| D | 统一纸张 A4/Letter 与水印坐标百分比安全区 | 实用/版式 | 16 | 13 | 10 | 7 | 7 | 10 | 4 | 2 | 69 | 落选：触碰栅格化/绘制核心，版式回归高风险 |
| V | 多层水印叠加（主水印 + 页眉/页脚） | 创意/实用 | 18 | 12 | 9 | 6 | 7 | 10 | 4 | 2 | 68 | 落选：同触碰绘制核心，范围失控 |
| F | ZIP 打包进度/防重复点击反馈 | 体验/健壮 | 13 | 12 | 9 | 7 | 7 | 10 | 4 | 2 | 64 | 落选：刻意同步打包，改异步有下载时序风险 |

> 剔除（不列为候选，避免凑数）：水印预设/角度/布局/平铺/占位符多行（v1.6/v1.22/v1.23）、失败单项/聚合诊断复制（v1.9/v1.24/v1.25）、失败自动重试主流程（v1.15，本轮 C 补手动重试）、完成通知/ETA/暂停/拖拽/勾选 ZIP/快捷键/历史统计/指纹/扁平化（均已具备）、CSV 导出与扩展字段（v1.8/v1.13/v1.17）、配置文件导入导出（v1.8，本轮 B 为运行历史，不同数据域）、剪贴板粘贴图片（v1.8 已支持 `clipboardData.files`）、结果成功/失败筛选（v1.10/v1.23 已有 all/ok/fail）、aria-live 进度播报（HTML 已有 8 处 polite + 2 role=status）、网页直选 NAS 目录（需后端，超单文件约束）、ZIP 加密（既有安全边界）。

入选组合说明：C 属“批量重试一致性”，E 属“环境可观测/自助排障”，B 属“运行数据可移植”，S 属“移动生成体验”，W 属“结果浏览效率”；全部为纯前端/静态检查、单文件离线、可 file:// 与非 loopback http E2E 验证，不触碰 AES-256/权限位/随机 owner 底层，不引入服务端/构建/外部依赖。

## 3. 精确改动设计（实施时以唯一字符串断言补丁，禁止裸替换）

> 行号以当前 v1.25 文件（`\n` 分隔）为准，仅作参考；补丁脚本 `evidence/apply-v126.py` 每组 old 命中数断言，任一不符即整体不写回（事务保护）。Python `splitlines()` 对特殊 Unicode 分隔符有行号偏移，禁止用其行号定位。

- P01 版本号：主文件内 `v1.25.0` 共 11 处（`#appVersion` L1254、CSS 注释、元数据注释、fallback 版本字符串、偏好/异常注释等）全部替换为 `v1.26.0`（期望命中 11，实施时以 `count` 复核）；`v1.24.0` 残留 0、`v1.23.0` 仅保留 1 处 CSS 历史注释、`v1.22.0` 残留 0。
- P02 C 手动重试：`retryFailed()` 内 `var result = await processFileItem(item, k, batchStamp, opts, usedOut, desiredName, conflictStrategy);`（L9423，唯一）替换为 `processFileItemWithAutoRetry(...)` 同参调用。
- P03 S Wake Lock：新增 `acquireScreenWakeLock/releaseScreenWakeLock/syncScreenWakeLock` 与 `wakeLockSentinel`、`visibilitychange` 重获；`updateRunState()` 末尾 `updateBeforeUnloadGuard();`（L7414）前插入 `syncScreenWakeLock();`。
- P04 B 历史导入导出：HTML history-head 加两按钮、historyPanel 后加 `#historyInput`；el 缓存加 3 项；新增 `exportRunHistory/importHistoryFile`；bindEvents 在 `clearHistoryBtn` 绑定（L9891）后加绑定。
- P05 E 自检面板：config-row 在 `#historyBtn`（L1578）后加 `#envCheckBtn`；resultDetailModal 结束（L1717）后加 `#envCheckModal`；el 缓存加 3 项；新增 `collectEnvChecks/renderEnvCheck/openEnvCheck/closeEnvCheck`；bindEvents 绑定；Escape 处理器加分支。
- P06 W 详情导航：modal-head（L1694-1697）加导航组；el 缓存加 3 项；新增 `getDetailNavItems/updateDetailNav/navigateDetail`；`openResultDetail` 末尾调 `updateDetailNav()`；bindEvents 绑定；keydown 在 Escape 分支（L10258）前加详情 Arrow 分支。
- P07 CSS：新增 `.history-head-actions`、`.detail-nav`、`.detail-nav-label`、`.env-check-list/.env-check-item/.env-check-dot/.env-check-advice` 等少量样式，全部使用既有变量（`--sheet/--rule/--ink/--ink-soft/--seal/--caution/--verified/--paper`），深色模式自动适配，不引入外部字体/图片。
- P08 i18n：zh/en 同步新增 `history.export/import/exported/imported/importError/importEmpty/importBadJson`、`env.open/title/close/intro/ok/warn/bad/advice.*`、`detail.prev/next/navLabel`、`status.wakeLockOn/Off`（如使用）等键，键集合一致（Y 门禁）；所有新增可见文案走 `tr()`/`data-i18n`。
- P09 静态检查：复制 v1.25 `static-check.py` 为 v1.26 版，更新版本号断言（v1.26.0≥8、残留 v1.25.0=0、v1.23.0=1）、符号清单加入 C/E/B/S/W 关键符号与新 id、保留 14 块 `node --check`、零外链、i18n zh/en 键一致与引用完整性门禁；结构断言加 `envCheckModal/historyInput/detailPrevBtn`。
- P10 专项 E2E `e2e-v126-retry-history-wakelock-env-detailnav.py`（Playwright + Chromium）：覆盖 V/C/B/S/E/W 六组（见 §4.1）。
- P11 全量回归：复制 v1.25 regression 6 脚本 + v1.25 专项到 `/tmp/v126-regression/`，仅适配版本断言 `v1.26.0` 与 OUT 隔离，不改历史归档。
- P12 归档：record 后写全角 README 双写、更新 INDEX/CHANGELOG/根 README/run-log/schedule、重建 code-snapshot、F 盘备份并哈希校验、present_files 交付。

## 4. 验收标准

### 4.1 专项 E2E（Playwright + Chromium，file:// 为主，E 另用非 loopback http 对照）

1. **V 版本/离线**：`#appVersion==='v1.26.0'`；零真实外部 http(s) 请求；无意外 pageerror。
2. **C 手动重试自动重试**：
   - 开关关（默认）：越界页范围 PDF 主流程失败 → 点“重试失败”，结果仍失败、失败结果无 `autoRetries`（或为 0），不产生额外重试等待；
   - 开关开：开启 `#autoRetryFailed` 后重试同一确定性失败夹具，`processFileItemWithAutoRetry` 最多 3 次尝试，失败结果 `autoRetries===2`（详情“自动重试”行可见）；取消/暂停不破坏既有语义。
3. **B 历史导出/导入**：预置历史后刷新，点导出监听 download，JSON 含 `kind:"run-history"` 与 `history` 数组；导入构造 JSON（含重复 id）断言合并去重、最多 20 条、列表渲染；损坏 JSON 与非数组分别出现友好错误且原历史不变；导出文件不含密码字段。
4. **S 屏幕常亮**：mock `navigator.wakeLock` 时，生成小 PDF 期间 `request('screen')` 被调用、完成后 `release()` 被调用；不 mock 环境生成成功且无 pageerror（降级）；取消后释放。
5. **E 环境自检**：点 `#envCheckBtn` 打开 `#envCheckModal`，`#envCheckList` 含安全上下文/WebCrypto/本地存储/剪贴板/WakeLock/通知/pdfjs/OfflineDL 等关键项且每项有状态；file:// 下安全上下文为 ok；非 loopback http 下安全上下文为 warn；关闭按钮/遮罩/Esc 可关闭；无外部请求。
6. **W 详情导航**：生成 3 个成功 PDF，打开第 1 条详情，`#detailNavLabel` 为 `1/3`、`#detailPrevBtn` disabled；点 next 与按 ArrowRight 均切到下一条（`#detailSourceName` 变化、label 递增）；末条 next disabled；ArrowLeft 回退；Esc 关闭详情；zh/en 下按钮文案非 key 原文。

### 4.2 全量回归（/tmp 副本适配，不改 upgrade-versions 历史归档）

- 静态：全部内联 `<script>` 块 `node --check` 通过；零外部 http(s) script/link；HTMLParser 静态检查；版本号 v1.26.0≥8、残留 v1.25.0=0、v1.23.0 仅 1 处 CSS 历史注释。
- smoke（v1.21 脚本副本，版本断言改 v1.26.0，取消段沿用）、edge 4/4、v1.16 主回归 34/34、v1.19 38/38、v1.20 41/41、v1.24 专项 32/32、v1.25 专项 31/31；加密夹具 `/tmp/pdf-encrypt-check/sample-text.pdf` 若跨天丢失用 reportlab 重建（仅测试夹具，非产品改动）。
- 重点：C 改动 `retryFailed` 后手动重试与主流程重试均不回归；S 接入 `updateRunState` 后生成/取消/失败均正确释放 Wake Lock；E/B/W 为纯新增，不影响既有生成/加密/ZIP/历史主流程。

### 4.3 安全与隐私红线

- 单文件 HTML、原生 JS、CSS/JS/图标内联、file:// 双击可用、文件不上传、默认零外部网络依赖。
- C 复用既有自动重试与协作式取消，不改变加密/权限底层；S 不持久化、不申请敏感权限；B 导出/导入仅运行摘要（无密码/文件内容/Cookie），导入为 JSON 数据不执行代码；E 只读检测、存储探针写后即删、不读文件内容/密码/Cookie。
- 不创建/修改定时任务、不 git push、不生产/公开发布、不删除用户原始文件、不支付、不改凭据、不对外发送；日志/报告/README/run-log 不含密码/Cookie/token。

## 5. 回滚与归档

- 回滚：用 `pdf-watermark-tool_v1.25.0.html`（SHA `7583c137…`）覆盖 `pdf-watermark-tool.html` 即可回到 v1.25.0；本版新增偏好键（若有）均为纯偏好，旧版本忽略，无数据库/服务端迁移；B 导入的历史仅写入既有 `wb-image-pdf-run-history-v1` 键，旧版可正常读取（字段为超集）。
- 归档：`upgrade-versions/versions/v1.26.0/`（upgrade-plan.md、implementation-notes.md、verification-report.md、manifest.json、全角 `readme-（v1.26.0）.md`、专项 E2E 脚本与输出、static-check 脚本与输出、evidence/apply-v126.py、regression/、code-snapshot.tar.gz）；根目录双写 `pdf-watermark-tool_v1.26.0.html` 与 `readme-（v1.26.0）.md`；更新 INDEX.md、CHANGELOG.md、根 README.md、run-log.json、schedule-plan.json；F 盘 `F:\我的小程序\pdf-watermark-tool` 备份并哈希校验。
