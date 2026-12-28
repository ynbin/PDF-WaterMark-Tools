# 图片型PDF水印工具_离线版 v1.28.0 升级方案

- 基线：v1.27.0（工作主文件 `pdf-watermark-tool.html`，SHA-256 `d8b9d0d290c138f395cb92e65ae7e58d71b6bdb698fcd1956bbe9f2865e4951e`，3,507,811 B；与 `pdf-watermark-tool_v1.27.0.html` 同 SHA，完整未损坏；补丁前干净副本 `/tmp/v128-build/before-v128.html`）。
- 日期：2026-12-12（Asia/Shanghai，周六）23:00 窗口，23:07 启动。
- 触发：第二个 7 天周期第 7 次定时触发（cycle-local=7，全局 trigger_number=14）；以最新成功版本 v1.27.0 为基线，不回退、不覆盖历史版本。本次为第二周期收官版本，完成常规归档后额外生成第二份《一周升级总结》。
- 主题：**结果收尾定位、详情下载、水印输入预警、历史检索与无障碍动效增强包**（组合实施评分最优 5 个方案 C/B/A/D/E，逐项可运行、可验证）。
- 与并行支线的关系：本轮不登录 NAS；GitHub 上传支线（私有仓 `ynrencn/pdf-watermark-tool`）与本定时版本解耦，不在本轮执行 git push。

## 1. 目标与范围

### 1.1 必做（In Scope，5 个入选方案，按总分排序）

1. **C 水印文字实时字数统计与超长视觉预警**（实用/健壮，89 分）
   - 现状核实：`#wmText`（HTML L1400）为 `<textarea rows="2" maxlength="120">`，下方仅有静态 `wm.textHint`（L1401）；`onParamChange()`（app.js L4994）绑定 `wmText` 的 input/change，但无字数反馈；`validate()`（L2150 附近）仅校验空文本，不提示长文本在当前字号/角度下斜向平铺可能溢出。`maxlength=120` 已硬限制输入长度，故预警定位为“视觉溢出风险”而非超长输入。
   - 实现：
     - HTML：在 `#wmText` 的 `<small data-i18n="wm.textHint">` 后新增 `<div class="wm-text-meta"><span id="wmTextCount" class="wm-text-count" aria-live="polite"></span><span id="wmTextWarn" class="wm-text-warn" hidden></span></div>`。
     - el 缓存新增 `wmTextCount/wmTextWarn`。
     - 常量 `WM_TEXT_SOFT_LIMIT = 60`（软预警阈值，仅提示不阻断）。
     - 新增 `updateWmTextCount()`：`var n = el.wmText.value.length;` 写 `wm.textCount`（`{n}/{max}`，max=120）；`n > WM_TEXT_SOFT_LIMIT` 时显示 `#wmTextWarn`（`wm.textLongWarn`）并给计数加 `is-warn` 类，否则隐藏并移除类。
     - 调用点：`onParamChange()` 开头调用（输入即更新）；`applyWmSettings()` 恢复设置写入 `el.wmText.value` 后调用一次；初始化绑定后调用一次。
   - 安全：纯本地文本长度计算，不读取/上传内容；不改变水印绘制核心与持久化结构。
   - 验证：输入 70 字符→计数显示 `70/120`、预警可见且计数高亮；清空→预警隐藏；zh/en 文案无裸键；无 pageerror。

2. **B 结果详情弹窗内“下载此结果”**（结果浏览效率，88 分）
   - 现状核实：结果行（`renderResults` L3852-3858）已有 `a.js-dl-pdf`（`href=item.blobUrl` + `download=safeDownloadName(item.name)`），但结果详情弹窗 `#resultDetailModal`（HTML L1741-1771）只有导航/关闭与 `<dl>` 信息，无下载入口；用户在详情里核对 SHA/大小后需关闭弹窗再到行内下载，路径偏长。`state.detailResult` 持有当前结果对象，成功项含 `blobUrl` 与 `bytes`。
   - 实现：
     - HTML：在详情弹窗 `</dl>`（L1769）后、`.modal-dialog` 闭合前新增弹窗底部操作区 `<div class="modal-foot detail-foot"><a id="detailDownloadBtn" class="btn btn-secondary" download hidden data-i18n="detail.download">下载此结果</a></div>`（用 `<a download>` 复用原生下载，不使用隐藏 `a.click()`，与行内下载一致）。
     - el 缓存新增 `detailDownloadBtn`。
     - `populateResultDetail()`：`if (item.ok && item.blobUrl)` 时 `hidden=false`、`href=item.blobUrl`、`setAttribute('download', safeDownloadName(item.name))`；否则 `hidden=true` 并清空 href。加密成功项同样有 blobUrl（行内下载对所有 ok 项展示），保持一致。
     - 不新增 click 处理器（原生 download 即下载）；弹窗关闭/切换上一条/下一条时由 `populateResultDetail` 统一刷新。
   - 安全：下载的是本机已生成的 blob，不联网；失败/跳过项无 blobUrl 时按钮隐藏，避免空 href 导航。
   - 验证：生成 1 个成功 PDF→打开详情→`#detailDownloadBtn` 可见、`href` 以 `blob:` 开头、`download` 等于安全输出名；点击触发 Playwright download 事件且文件名正确；失败项详情按钮隐藏；zh/en 文案完整。

3. **A 生成完成自动定位结果区 + 焦点管理**（体验/无障碍，84 分；v1.27 R 顺延项本轮交付）
   - 现状核实：`generate()` 收尾（app.js L4247 `renderResults()`）后仅更新状态/通知，不滚动；全应用 `scrollIntoView` 仅用于队列定位（L2877）。长批次完成后结果区可能在视口外，用户需手动滚动。`#results` 容器（HTML L1680）当前无 `tabindex`。
   - 实现：
     - HTML：`#results` 增加 `tabindex="-1"` 与 `data-i18n-aria="results.sectionAria"`（屏幕阅读器可聚焦的结果区）。
     - 新增 `prefersReducedMotion()`：`return !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);`
     - 新增 `scrollResultsIntoView()`：若 `state.results.length` 且 `el.results && !el.results.hidden`，`el.results.scrollIntoView({ block:'start', behavior: prefersReducedMotion() ? 'auto' : 'smooth' })`；随后在 `document.activeElement` 为 `body` 或运行按钮时（避免抢占正在输入/操作的焦点）`try{ el.results.focus({preventScroll:true}); }catch(e){ el.results.focus(); }`。
     - 调用点：`generate()` 在 `renderResults()` 之后、`updateRunState()` 之前调用（仅主生成流程；`retryFailed` 本轮不接入，控制回归面）。
   - 安全：纯本地滚动/焦点，无网络；尊重 reduced-motion；不改变结果数据。
   - 验证：生成成功后 `#results` 顶部进入视口（`getBoundingClientRect().top` 在 [0, innerHeight)），`document.activeElement===#results`；emulate reduced-motion 时行为为 instant（无平滑动画）；取消且无结果时不滚动；无 pageerror。

4. **D prefers-reduced-motion 动效降级**（无障碍/健壮，84 分；与 A 强相关，同主题逐项交付）
   - 现状核实：应用内有 CSS transition/animation 与 `scrollIntoView({behavior:'smooth'})`，但全文件无 `prefers-reduced-motion` 媒体查询（grep 计数 0）。
   - 实现：
     - 在 `</style>`（HTML L1278）前新增全局降级块：
       ```css
       @media (prefers-reduced-motion: reduce) {
         *, *::before, *::after {
           animation-duration: 0.001ms !important;
           animation-iteration-count: 1 !important;
           transition-duration: 0.001ms !important;
           scroll-behavior: auto !important;
         }
       }
       ```
     - JS 侧 A 的 `prefersReducedMotion()` 复用同一系统偏好，保证平滑滚动在降级时改为 auto。
   - 安全：仅 CSS/JS 偏好读取，无外部资源；不影响功能与布局。
   - 验证：Playwright `emulate_media(reduced_motion='reduce')` 下，任一带 transition 的元素 `getComputedStyle().transitionDuration` 接近 `0.001ms`；静态检查断言媒体查询存在；默认（no-preference）下不强制覆盖。

5. **E 运行历史面板状态筛选 + 关键词搜索**（数据管理效率，82 分）
   - 现状核实：`#historyPanel`（HTML L1727-1737）头部仅有导出/导入/清空按钮，`#historyList` 由 `renderRunHistory()`（app.js L1406）全量渲染 `state.history`（最多 20 条）；v1.27 已加 CSV 导出与单条删除，但面板内无筛选/搜索。`#historyInput`（L1739）是 JSON 导入文件框，非搜索框，勿混淆。记录字段含 `trigger/startedAt/finishedAt/version/ok/total/failed/skipped/cancelled/bytes/durationMs/zipName`。
   - 实现：
     - HTML：在 `.history-head`（L1728-1734）之后、`#historyStats`（L1735）之前新增工具条：
       `<div class="history-filter-bar">
          <select id="historyFilter" class="history-filter-select" data-i18n-aria="history.filterAria" aria-label="历史状态筛选">
            <option value="all" data-i18n="history.filterAll">全部状态</option>
            <option value="success" data-i18n="history.filterSuccess">仅成功</option>
            <option value="failed" data-i18n="history.filterFailed">仅失败</option>
            <option value="cancelled" data-i18n="history.filterCancelled">仅取消</option>
          </select>
          <input id="historySearch" type="search" class="history-search" data-i18n-placeholder="history.searchPlaceholder" placeholder="搜索版本 / 时间 / ZIP">
        </div>`
     - el 缓存新增 `historyFilter/historySearch`；`state.historyFilter='all'`、`state.historyQuery=''`（会话内状态，不新增持久化键，避免存储迁移）。
     - 新增 `historyStatusOf(item)`：`item.cancelled ? 'cancelled' : (Number(item.failed)>0 ? 'failed' : 'success')`（skipped 不计为失败）。
     - 新增 `getFilteredHistory()`：先按 `historyFilter` 过滤，再按 `historyQuery`（小写）匹配 `version/zipName/trigger 文案/formatHistoryTime(...)` 拼接串；查询为空时返回过滤后的全量。
     - `renderRunHistory()`：用 `getFilteredHistory()` 替代直接遍历 `state.history`；过滤结果为空但 `state.history` 非空时渲染 `history.filterEmpty` 提示（区别于 `history.empty` 无历史）；删除单条后仍按当前筛选刷新（既有 `deleteHistoryRecord` 调用 `renderRunHistory` 自动生效）。
     - `bindEvents`：`historyFilter` change、`historySearch` input 触发 `renderRunHistory()`；`toggleHistoryPanel()` 打开时不重置筛选（保留会话选择）。
   - 安全：仅在本机已加载的历史摘要上做内存过滤，不发请求、不删除数据；筛选不影响 CSV 导出（CSV 仍导出全量 `state.history`，避免筛选导致导出语义变化，在实施记录注明）。
   - 验证：预置 success/failed/cancelled 三条历史并刷新面板→筛选 failed 仅 1 行、cancelled 仅 1 行、success 仅 1 行；搜索版本号子串命中；无匹配显示 `history.filterEmpty`；切回 all 恢复 3 行；zh/en 文案完整；无 pageerror。

### 1.2 配套测试债（不占 5 方案名额，轻量评估）

- **K 协作式取消确定性 pending 慢夹具 E2E（v1.22–v1.27 连续顺延）**：本轮继续以 smoke 取消段（慢夹具 + 协作式停止）为证据；独立 pending 夹具存在悬挂/稳定性风险，不强行引入，如实顺延至下一周期，不伪造通过。

### 1.3 不做（Out of Scope，避免扩散）

- 不做 G 配置 JSON 一键复制（80 分，与 v1.8 配置导出文件、v1.27 N 导入预览高度重叠，剪贴板权限有抖动，顺延）；不做 F 存储写入失败可见告警（74，触碰 4 处持久化路径与静默 catch，回归面中，顺延）；不做 H 结果 CSV 加水印审计列（75，结果项未逐文件保存水印参数，需改生成上下文，顺延）；不做 I 首次使用引导（72，主观 UX、headless 可测性弱）；不做 J 序号起始值/补零可配置（71，触碰命名归一化与生成 claimOutputName，回归面中）；不做 N 预览“适应窗口”（72，与既有缩放/复位重叠）。
- 不做 T 本地图片 Logo 水印（触碰绘制核心与持久化，范围偏大）；不做 D 纸张安全区/V 多层水印（触碰栅格化绘制核心，版式回归高风险）；不做 F ZIP 打包进度（刻意同步打包，改异步有下载时序风险）。
- 不改变 AES-256/权限位/随机 owner 密码底层（v1.16/v1.19/v1.20 回归兜底）；不新增任何密码持久化；B 下载与 C/E 均不涉及密码。
- 不修改 `upgrade-versions/` 下任何历史版本目录；全量回归脚本仅在 `/tmp/v128-regression/` 副本适配版本号与输出目录。
- 不创建/修改定时任务、不 git push、不生产/公开发布、不删除用户原始文件、不支付、不改凭据、不对外发送。

## 2. 候选发散与统一评分（12 项，权重合计 100）

评分维度与权重：用户价值 25、可行性 20、低回归风险 15（风险越低分越高）、低维护成本 10、可测试性 10、安全合规 10、易回滚 5、工作量收益 5（风险/成本/难度类按越低越好计分）。

| # | 候选 | 类型 | 用户25 | 可行20 | 低风险15 | 低维护10 | 可测试10 | 安全10 | 易回滚5 | 工作量5 | 总分 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C | 水印文字实时字数统计 + 超长视觉预警 | 实用/健壮 | 17 | 19 | 15 | 9 | 9 | 10 | 5 | 5 | **89** | 入选 |
| B | 结果详情弹窗内“下载此结果” | 效率 | 16 | 19 | 15 | 9 | 9 | 10 | 5 | 5 | **88** | 入选 |
| A | 生成完成自动定位结果区 + 焦点管理 | 体验/无障碍 | 17 | 18 | 13 | 8 | 9 | 10 | 5 | 4 | **84** | 入选 |
| D | prefers-reduced-motion 动效降级 | 无障碍/健壮 | 13 | 19 | 15 | 9 | 9 | 10 | 5 | 4 | **84** | 入选 |
| E | 运行历史面板状态筛选 + 关键词搜索 | 数据管理效率 | 16 | 17 | 13 | 8 | 9 | 10 | 5 | 4 | **82** | 入选 |
| G | 配置 JSON 一键复制到剪贴板 | 效率 | 12 | 18 | 14 | 8 | 8 | 10 | 5 | 5 | 80 | 落选：与配置导出/导入预览重叠，剪贴板权限抖动 |
| H | 结果 CSV 增加水印参数审计列 | 可维护/审计 | 13 | 16 | 12 | 8 | 8 | 10 | 5 | 3 | 75 | 落选：结果项未逐文件存水印参数，需改生成上下文 |
| F | 本地存储写入失败可见告警（关键持久化 safeSetItem） | 健壮性 | 15 | 15 | 10 | 7 | 9 | 10 | 5 | 3 | 74 | 落选：触碰 4 处持久化与静默 catch，回归面中，顺延 |
| K | 协作式取消确定性 pending 慢夹具 E2E（测试债） | 可测试性 | 8 | 13 | 14 | 9 | 10 | 10 | 5 | 3 | 72 | 落选：smoke 取消段已覆盖，连续顺延下一周期 |
| I | 首次使用空状态分步引导 | 体验/创意 | 13 | 14 | 12 | 7 | 8 | 10 | 5 | 3 | 72 | 落选：主观 UX、headless 可测性弱 |
| N | 水印预览“适应窗口”缩放按钮 | 体验效率 | 12 | 15 | 12 | 8 | 7 | 10 | 5 | 3 | 72 | 落选：与既有缩放/复位重叠 |
| J | 输出命名序号起始值/补零位数可配置 | 实用 | 13 | 15 | 11 | 7 | 7 | 10 | 5 | 3 | 71 | 落选：触碰命名归一化与 claimOutputName，回归面中 |

> 剔除（不列为候选，避免凑数）：Ctrl/⌘+Enter 生成（v1.9 前已存在，app.js L5191）、文件名非法字符清洗（`safeDownloadName` L400/`sanitizeNamePart` L969 已替换 `\\:*?"<>|`）、结果行单文件下载（`a.js-dl-pdf` L3852 已存在，本轮 B 仅补详情弹窗入口）、生成失败重试/自动重试（v1.9/v1.15/v1.26）、历史 JSON 导入导出/CSV/单条删除（v1.26/v1.27）、配置导入预览闸门（v1.27 N）、队列清理已成功源文件（v1.27 X）、预览导出 PNG（v1.27 J）、深色模式/快捷键帮助/焦点陷阱/ARIA/移动端/环境自检/全局异常兜底/屏幕常亮/详情前后导航（均已具备）、ZIP manifest/扁平化/排序/选中 ZIP、完成通知/ETA/暂停/拖拽/勾选/指纹/统计仪表盘（均已具备）、网页直选 NAS 目录（需后端，超单文件约束）、ZIP 加密（既有安全边界）。

入选组合说明：C 属“输入即时反馈”，B 属“详情收尾效率”，A/D 属“完成定位与无障碍动效”（强相关合并为同一主题但逐项交付），E 属“历史数据检索”；全部为纯前端/静态检查、单文件离线、可 file:// E2E 验证，不触碰 AES-256/权限位/随机 owner 底层，不引入服务端/构建/外部依赖。

## 3. 精确改动设计（实施时以唯一字符串断言补丁，禁止裸替换）

> 行号以当前 v1.27 文件（`\n` 分隔，共 11161 行）为准，仅作参考；补丁脚本 `evidence/apply-v128-*.py` 每组 old 命中数断言，任一不符即整体不写回（事务保护）。

- P01 版本号：主文件内 `v1.27.0` 共 14 处（`#appVersion`、CSS 注释、元数据/兜底版本字符串、注释等）全部替换为 `v1.28.0`（期望命中 14，实施时以 `count` 复核）；`v1.27.0` 残留 0；`v1.23.0` 仅保留 1 处 CSS 历史注释、`v1.20.0` 保留 2 处历史注释（不强制改）。
- P02 C 水印字数：`#wmText` 后加 `.wm-text-meta`（count+warn）；el 缓存 +2；新增 `WM_TEXT_SOFT_LIMIT/updateWmTextCount`；`onParamChange` 与 `applyWmSettings`、初始化调用。
- P03 B 详情下载：详情弹窗 `</dl>` 后加 `#detailDownloadBtn`（a[download]）；el 缓存 +1；`populateResultDetail` 按 blobUrl 显隐并写 href/download。
- P04 A 自动滚动焦点：`#results` 加 `tabindex="-1"` 与 aria；新增 `prefersReducedMotion/scrollResultsIntoView`；`generate()` 在 `renderResults()` 后调用。
- P05 D 动效降级：`</style>` 前加 `@media (prefers-reduced-motion: reduce)` 全局块。
- P06 E 历史筛选：history-head 后加 `.history-filter-bar`（select+search）；el 缓存 +2；`state.historyFilter/historyQuery`；新增 `historyStatusOf/getFilteredHistory`；`renderRunHistory` 改用过滤结果与空态；bindEvents 绑定。
- P07 CSS：新增 `.wm-text-meta/.wm-text-count/.wm-text-warn.is-warn`、`.detail-foot`、`.history-filter-bar/.history-filter-select/.history-search` 等少量样式，全部使用既有 CSS 变量（`--sheet/--rule/--ink/--ink-soft/--seal/--caution/--verified/--paper`），深色模式自动适配，不引入外部字体/图片。
- P08 i18n：zh/en 同步新增 `wm.textCount/wm.textLongWarn`、`detail.download`、`results.sectionAria`、`history.filterAria/filterAll/filterSuccess/filterFailed/filterCancelled/searchPlaceholder/filterEmpty` 等键，键集合一致（Y 门禁）；所有新增可见文案走 `tr()`/`data-i18n`。
- P09 静态检查：复制 v1.27 `static-check.py` 为 v1.28 版，更新版本号断言（v1.28.0≥8、残留 v1.27.0=0）、符号清单加入 C/B/A/D/E 关键符号与新 id、保留 14 块 `node --check`、零外链、i18n zh/en 键一致与引用完整性门禁；结构断言加 `wmTextCount/detailDownloadBtn/historyFilter/historySearch` 与 reduced-motion 媒体查询。
- P10 专项 E2E `e2e-v128-cbaed.py`（Playwright + Chromium）：覆盖 C/B/A/D/E 五组（见 §4.1）。
- P11 全量回归：复制 v1.27 regression 7 脚本 + v1.27 专项到 `/tmp/v128-regression/`，仅适配版本断言 `v1.28.0` 与 OUT 隔离，不改历史归档。
- P12 归档：record 后写全角 README 双写、更新 INDEX/CHANGELOG/根 README/run-log/schedule-plan、重建 code-snapshot、F 盘备份并哈希校验、生成第二份《一周升级总结》、present_files 交付。

## 4. 验收标准

### 4.1 专项 E2E（Playwright + Chromium，file:// 为主）

1. **V 版本/离线**：`#appVersion==='v1.28.0'`；零真实外部 http(s) 请求；无意外 pageerror。
2. **C 水印字数**：默认计数 `0/120`；输入 70 字符→计数 `70/120`、`#wmTextWarn` 可见且计数含 is-warn；清空→预警隐藏；zh/en 文案非 key。
3. **B 详情下载**：生成 1 个成功 PDF→打开详情→`#detailDownloadBtn` 可见、`href` 以 `blob:` 开头、`download` 非空；点击触发 download 事件；失败项详情按钮 hidden。
4. **A 自动滚动焦点**：生成成功后 `#results` 进入视口（top∈[0,innerHeight)）且 `document.activeElement===#results`；无结果/取消不滚动。
5. **D 动效降级**：`emulate_media(reduced_motion='reduce')` 下过渡时长被压到 ~0.001ms；默认偏好不强制。
6. **E 历史筛选搜索**：种子 success/failed/cancelled 三历史→筛选 failed/cancelled/success 各 1 行；搜索版本子串命中；无匹配显示 filterEmpty；all 恢复；筛选不影响 CSV 全量导出。
7. **Y 双语**：en 下新增按钮/占位符文案为英文而非 key 原文；zh 下中文正确；zh/en 键集合一致由静态门禁保证。

### 4.2 全量回归（/tmp 副本适配，不改 upgrade-versions 历史归档）

- 静态：全部内联 `<script>` 块 `node --check` 通过；零外部 http(s) script/link；HTMLParser 静态检查；版本号 v1.28.0≥8、残留 v1.27.0=0。
- smoke（v1.21 脚本副本，版本断言改 v1.28.0，取消段沿用）、edge 4/4、v1.16 主回归 34/34、v1.19 38/38、v1.20 41/41、v1.24 32/32、v1.25 31/31、v1.26 专项 39/39、v1.27 专项 41/41；加密夹具 `/tmp/pdf-encrypt-check/sample-text.pdf` 若跨天丢失用 reportlab 重建（仅测试夹具，非产品改动）。
- 重点：C 改动 wmText 输入链路不影响水印生成与预览；B 仅在详情弹窗新增锚点，不影响行内下载与详情导航（W）/复制（Q）；A 在 generate 收尾新增滚动/焦点，不影响结果数据、ZIP 与状态；D 仅 CSS 媒体查询与一个只读 helper；E 仅在历史面板内存过滤，不影响历史 JSON/CSV 导入导出与单条删除（P）。

### 4.3 安全与隐私红线

- 单文件 HTML、原生 JS、CSS/JS/图标内联、file:// 双击可用、文件不上传、默认零外部网络依赖。
- C 仅本地文本长度；B 下载本机 blob；A/D 本地滚动/偏好；E 仅过滤本机历史摘要；均不涉及密码/Cookie/token，不发请求。
- 不创建/修改定时任务、不 git push、不生产/公开发布、不删除用户原始文件、不支付、不改凭据、不对外发送；日志/报告/README/run-log 不含密码/Cookie/token。

## 5. 回滚与归档

- 回滚：用 `pdf-watermark-tool_v1.27.0.html`（SHA `d8b9d0d2…e4951e`）覆盖 `pdf-watermark-tool.html` 即可回到 v1.27.0；本版不新增持久化键（E 筛选仅会话状态），回滚后新增入口随旧版消失，不影响既有 localStorage 数据。
- 归档：`upgrade-versions/versions/v1.28.0/`（upgrade-plan.md、implementation-notes.md、verification-report.md、manifest.json、全角 `readme-（v1.28.0）.md`、专项 E2E 脚本与输出、static-check 脚本与输出、evidence/apply-v128.py、regression/、code-snapshot.tar.gz）；根目录双写 `pdf-watermark-tool_v1.28.0.html` 与 `readme-（v1.28.0）.md`；更新 INDEX.md、CHANGELOG.md、根 README.md、run-log.json、schedule-plan.json；F 盘 `F:\我的小程序\pdf-watermark-tool` 备份并哈希校验；第二份《一周升级总结-第二周期.md》随版本交付。
