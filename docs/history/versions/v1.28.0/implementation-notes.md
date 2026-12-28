# 实施记录：v1.28.0（第二周期第 7 次定时触发，收官版本）

- 触发时间：2026-12-12 23:00 窗口（实际 23:07 启动，Asia/Shanghai 周六），全局 trigger_number=14，cycle_local=7。
- 基线：最新成功版 **v1.27.0**（`pdf-watermark-tool.html` 与 `pdf-watermark-tool_v1.27.0.html` 均 3,507,811 B，SHA-256 `d8b9d0d290c138f395cb92e65ae7e58d71b6bdb698fcd1956bbe9f2865e4951e`，完整未损坏）。补丁前干净副本 `/tmp/v128-build/before-v128.html`。未回退 v1.5、未覆盖任何历史版本。
- 运行环境：云主机 vm（Linux），node v22.23.4、python3.12.11、Playwright + `/usr/local/bin/chromium`。
- 主题：**结果收尾定位、详情下载、水印输入预警、历史检索与无障碍动效增强包**。

## 1. 候选发散与取舍

本轮共发散 **12 个互不重复候选**（覆盖实用功能、体验/创意效率、健壮性/可测试性/可维护性、无障碍等类型），按统一权重评分（用户价值 25、可行性 20、回归风险 15、维护成本 10、可测试性 10、安全合规 10、回滚难度 5、工作量收益 5；风险/成本/难度越低越好）。总分最高且在单文件离线约束下可安全完成的 5 个入选并在同一版本组合实施：

| 方案 | 类型 | 总分 | 入选理由 |
|---|---|---|---|
| C 水印文字实时字数 + 超长视觉预警 | 实用/健壮 | 89 | 输入即时反馈，纯本地长度计算，零持久化与绘制核心改动，可 E2E 确定性验证 |
| B 结果详情弹窗内“下载此结果” | 结果浏览效率 | 88 | 复用既有 blob 下载，补齐详情核对后的收尾路径，改动局限于弹窗 |
| A 生成完成自动滚动结果区 + 焦点管理 | 体验/无障碍 | 84 | 长批次完成后减少手动滚动；与 D 强相关，合并为同一主题逐项交付 |
| D prefers-reduced-motion 动效降级 | 无障碍/健壮 | 84 | 全局 CSS 媒体查询 + JS 偏好复用，风险极低，可运行时验证 |
| E 运行历史状态筛选 + 关键词搜索 | 数据管理效率 | 82 | 历史记录增多后的检索效率；仅会话内内存过滤，不影响 JSON/CSV 导入导出 |

落选候选（评分与原因详见 `upgrade-plan.md` §2）：G 配置 JSON 一键复制(80，与导出/导入预览重叠)、H 结果 CSV 加水印审计列(75，结果项未逐文件存水印参数)、F 存储写入失败可见告警(74，触碰 4 处持久化)、K 取消确定性 E2E 测试债(72，smoke 已覆盖，连续顺延)、I 首次使用引导(72)、N 预览适应窗口(72)、J 序号起始/补零可配置(71)。

## 2. 实际改动（工作主文件 `pdf-watermark-tool.html`）

所有产品改动均通过 `/tmp/v128-build/evidence/apply-v128-*.py` 事务式补丁落地：每组 old 锚点先做出现次数断言，全部命中后一次性写回，失败即中止、不写盘。

### 2.1 HTML 结构 / CSS / 文案（阶段 1，apply-v128-1-html-i18n.py）
- 版本号字面量 v1.27.0 → v1.28.0（详见 §4 过程修正）。
- **C**：`#wmText` 的 `wm.textHint` 后新增 `.wm-text-meta`，含 `#wmTextCount`（`aria-live="polite"`）与 `#wmTextWarn`（默认 hidden）。
- **A**：`#results` 增加 `tabindex="-1"` 与 `data-i18n-aria="results.sectionAria"`，使结果区可被程序聚焦。
- **E**：历史面板 `#historyStats` 前新增 `.history-filter-bar`，含 `#historyFilter`（全部/成功/失败/取消）与 `#historySearch`（type=search，占位符走 i18n）。
- **B**：结果详情弹窗 `</dl>` 后新增 `.modal-foot.detail-foot`，内含 `#detailDownloadBtn`（`<a download hidden>`，`data-i18n="detail.download"`）。
- **D**：`</style>` 前新增 `@media (prefers-reduced-motion: reduce)` 全局降级块（animation/transition 时长压到 .001ms、iteration-count=1、scroll-behavior:auto），并补充 `.wm-text-meta/.wm-text-count/.wm-text-warn/.detail-foot/.history-filter-bar` 少量样式，全部使用既有 CSS 变量。
- i18n：zh/en 字典对称新增 **11 个键**（`wm.textCount`、`wm.textLongWarn`、`detail.download`、`results.sectionAria`、`history.filterAria`、`history.filterAll/Success/Failed/Cancelled`、`history.searchPlaceholder`、`history.filterEmpty`），静态检查 zh=en=561、引用零缺失。

### 2.2 应用 JS 逻辑（阶段 2，apply-v128-2-js.py；阶段 3/4 修正）
- el 缓存新增 `wmTextCount/wmTextWarn`、`detailDownloadBtn`、`historyFilter/historySearch`；`state` 新增会话态 `historyFilter:'all'`、`historyQuery:''`（**不写入 localStorage**）。
- **C**：新增 `WM_TEXT_SOFT_LIMIT=60` 与 `updateWmTextCount()`（写 `{n}/{max}` 计数、超阈值加 `is-warn` 并显示预警文案）；接入 `onParamChange()`、`applyWmSettings()` 恢复赋值后、初始化 `restoreWmSettings()` 后。
- **B**：`populateResultDetail()` 按 `item.ok && item.blobUrl` 显隐 `#detailDownloadBtn`，成功项写 `href=item.blobUrl` 与 `download=safeDownloadName(item.name)`，失败/跳过项隐藏并移除 href；不新增 click 处理器，复用原生下载。
- **A**：新增 `prefersReducedMotion()` 与 `scrollResultsIntoView()`（结果非空且可见时 `scrollIntoView`，平滑/即时按偏好选择；仅当 activeElement 为 body 或运行按钮时才 `focus({preventScroll:true})`，避免抢占输入焦点）；在 `generate()` 的 `renderResults()` 之后调用。
- **E**：新增 `historyStatusOf(item)`（cancelled 优先，其次 failed>0，否则 success）与 `getFilteredHistory()`（状态过滤 + 版本/时间/ZIP/计数等字段小写关键词匹配）；`renderRunHistory()` 改用过滤结果，并在“有历史但筛选为空”时渲染 `history.filterEmpty` 空态；`bindEvents()` 绑定 select 的 change 与 search 的 input。
- **D**：JS 侧 `prefersReducedMotion()` 与 CSS 媒体查询共用同一系统偏好。

### 2.3 过程中发现并修复的问题（如实记录）
1. **版本号替换不完整（阶段 1 脚本缺陷，静态检查拦截）**：事务循环对每个锚点使用 `replace(old,new,1)`，版本号锚点断言计数=14 但只替换了第 1 处；静态检查报 `v1.28.0 count too low: 2`、`residual v1.27.0: 13`。核对 13 处上下文（版本徽标 L1307、5 处 fallback 版本串、6 处版本段注释）后，按本项目“上一版本字面量全局清零”约定（v1.27 检查即要求 v1.26.0=0）全局补替换。最终 v1.28.0 出现 15 次（14 处原字面量 + 1 处本轮新增 CSS 段注释），v1.27.0 残留 0。
2. **C 函数作用域错误（专项 E2E 拦截，阶段 4 修复）**：`onParamChange()` 实际嵌套在 `bindEvents()` 内（非 IIFE 顶层），阶段 2 把 `updateWmTextCount` 定义插在同一嵌套层，导致外层 `applyWmSettings()`（恢复设置时）与初始化调用抛 `updateWmTextCount is not defined`（事件回调内可见，故手动输入测试通过，具有迷惑性）。首轮 E2E 35/36 且每个上下文都有该 pageerror。阶段 4 将常量与函数上移到 IIFE 外层 `applyWmSettings` 之前，嵌套的 `onParamChange` 经作用域链仍可调用；修复后 14 个脚本块 `node --check` 全过、静态 PASS、E2E 36/36。
3. **预警文案未写入（阶段 3 补全）**：初版 `#wmTextWarn` 只切换 hidden，未设置 textContent，会形成空提示与未使用键；阶段 3 在显示前写入 `tr('wm.textLongWarn')`。
4. **E2E 测试脚本自身两处修正（非产品缺陷）**：① E 组在 `goto_ready` 前对 about:blank 调 localStorage 触发 SecurityError，改为先 goto 建立 file:// 源再 seed；② C 组初始计数断言由硬编码 `0/120` 改为与 `#wmText` 实际 value 长度一致（初始化会恢复默认水印文本，长度为 6，正确显示 `6/120 字`）。

## 3. 关键决策与边界

- 保持核心约束：单文件 HTML、原生 JS、CSS/JS/图标内联、`file://` 双击可用、文件不上传、默认零外部网络依赖（静态检查真实标签外部引用为 0）、保留中英文切换与既有 PDF/图片/文件夹/ZIP/水印能力。
- 不引入服务端/账号/付费 API/构建步骤；E 筛选仅会话状态，**不新增 localStorage 键**，回滚后无数据迁移负担。
- 不触碰 AES-256/权限位/随机 owner 密码底层（v1.16/v1.19/v1.20 回归兜底）；B 下载与 C/E 均不涉及密码、Cookie、token。
- A 仅接入主生成流程 `generate()`，未接入 `retryFailed`，控制回归面；E 仅在历史面板内存过滤，不影响历史 JSON/CSV 导入导出与单条删除（P）。
- 本轮不登录 NAS、不执行 git push；GitHub 上传支线与本定时版本解耦。

## 4. 产物与归档

- 工作主文件：`pdf-watermark-tool.html`（最终 3,514,422 B，SHA-256 `56a3d87b5e772da104c39b754128045b3b5a8faa9e71c86959f1097fa9edc84e`）。
- 版本化副本：`pdf-watermark-tool_v1.28.0.html`（与主文件同 SHA）。
- 版本目录：`upgrade-versions/versions/v1.28.0/`（方案、本记录、验证报告、manifest、全角版本 README、static-check 脚本与输出、专项 E2E 脚本与输出、evidence 补丁、regression 脚本与日志、code-snapshot.tar.gz）。
- 全角版本 README 双写：项目根 `readme-（v1.28.0）.md` 与版本目录同名文件。
- 元数据：更新 `upgrade-versions/INDEX.md`（record 自动）、`CHANGELOG.md`、根 `README.md`、`run-log.json`（trigger14 + local_backup）、`schedule-plan.json`（第二周期 completed_count=7）。
- 本地备份：云端归档后切换 MYREMOTEPC（582478）下载至 `F:\我的小程序\pdf-watermark-tool`，哈希校验结果以 `run-log.json` 当次 `local_backup` 为准。

## 5. 已知问题 / 遗留限制

- 专项 E2E 中 `e2e-v125` 本地 HTTP 服务器在客户端断开时打印 `BrokenPipeError` 堆栈（socketserver 收尾噪声），该脚本 EXIT=0、31/31 通过，非产品缺陷。
- E 筛选为当前面板会话状态，刷新后回到“全部”；未做筛选条件持久化（刻意避免新增存储键）。
- A 的自动滚动在 headless 平滑动画下以焦点断言作为确定性验证（`activeElement===#results`），未强依赖滚动像素位置；真实浏览器行为为 `scrollIntoView`。
- 第二周期 7 次触发到本版本收官，RRULE COUNT=7 已用尽；不自动启动 v1.29.0，如需续期须另行创建/更新定时任务（本轮严禁）。
