# v1.23.0 实施记录（implementation-notes）

- 版本：v1.23.0（MINOR，向后兼容功能）
- 触发：第二个 7 天周期第 2 次定时触发（cycle-local=2，全局 trigger_number=9），2026-12-07 23:06 启动（23:00 窗口）；定时任务自动执行，非手动试运行。
- 基线：v1.22.0（`pdf-watermark-tool.html` SHA-256 `a9ec0f05…bada11d6`，3,415,516 B，与 `pdf-watermark-tool_v1.22.0.html` 同 SHA，完整未损坏）。
- 主题：**结果排序与队列去重、水印/命名录入效率、结果区无障碍增强包**（组合实施评分最优 5 个方案 A/E/C/G/F）。
- 最终主文件 SHA-256：`fbf2128731fe988536ebf20d0a91c80f8ebe94c7f10ee27e728fd1effa86d245`，3,428,838 B。

## 1. 候选发散与取舍（12 个候选，评分见 upgrade-plan.md）

权重：用户价值 25 / 可行性 20 / 低回归风险 15 / 低维护 10 / 可测试 10 / 安全 10 / 易回滚 5 / 工作量收益 5（风险、成本、难度类越低越好计分）。

入选（严格总分前 5，均在单文件离线约束下可安全完成）：

1. **A 结果列表排序 + 筛选统计联动（89）**：`#resultSort` 六选项（order/nameAsc/nameDesc/sizeDesc/durationDesc/failFirst），`state.resultSort` + localStorage 持久化；`getVisibleResults()` 在筛选后稳定排序；`#resultStats` 改为基于 `visibleResults` 归约。
2. **E 水印/命名占位符点击插入助手（89）**：`#wmPlaceholderChips`（5 个水印占位符）与 `#namePlaceholderChips`（7 个命名占位符），通用 `insertAtCursor()` 在光标处 `setRangeText` 并派发 input 事件复用既有校验/持久化/预览链路。
3. **C 结果区无障碍增强（89）**：结果复选框 `aria-label` 由固定文案改为含输出名的 `result.selectAria`；`#resultList role=list`、`.result-row role=listitem`；`#resultSummary` 的 `aria-live=polite` 经核查 v1.22 已存在（G3 伪缺口剔除，未重复改）。
4. **G 水印角度快捷预设条（87）**：`#wmAnglePresets` 0/45/-45/90° 按钮，点击写值并派发 input，复用 `onParamChange→updateSample`；新增 `syncAnglePresetActive()` 在 `updateSample()` 末尾按当前值同步 `is-active/aria-pressed`。
5. **F 队列体检重复内容一键去重勾选（84）**：复用 inspectQueue 的 SHA-256 指纹，在重复组汇总项内渲染 `#queueDedupeBtn`；`dedupeDuplicateSelection()` 只改 `state.selectedFiles`（全空态建立显式选择集合、已有勾选态仅处理重复组），**绝不删文件**，操作后刷新文件列表/全选态/命名预览/运行态/体检列表并提示取消数量。

落选/顺延：K 水印字符计数（82，maxlength=120 已硬限、增量低）、I 体检预警定位文件（79，与 F 同区域顺延）、M 运行历史摘要复制（78，与结果 CSV 重叠）、D 配置导入原子校验（77，合法路径稳定、提交顺序重构性价比低）、Q ZIP 条目排序（77，当前顺序跟随队列且 manifest 已完善）、B 确定性取消 E2E（75，配套测试债，见第 5 节）、N 移动触控增强（70，v1.10/v1.18 已覆盖）。剔除伪缺口：CSV BOM、存储写入容错、系统主题跟随、失败诊断复制、水印预览占位符渲染、ZIP 中文编码均已具备或与既定决策冲突，不重复立项。

## 2. 实际改动清单（小步事务补丁，apply-v123.py 34 组）

补丁脚本 `/tmp/v123-build/apply-v123.py` 对每组 `old` 做命中数断言（期望 1，版本号组期望 4），全部通过后才写回；首次运行在 G3 组命中 0 时整体退出、主文件未写回（事务保护生效），删除冗余 G3 后 34 组全部应用。

- 版本标识：主文件内 `v1.22.0` 4 处运行值（`#appVersion`、`recordRunHistory` fallback、`buildZipEntries` manifest fallback、另一处 fallback）→ `v1.23.0`；CSS 注释 1 处版本标记，合计 5 处。
- HTML：结果工具栏新增 `#resultSort`（6 option）；`#resultList` 加 `role="list"`；水印区新增 `#wmPlaceholderChips` 与 `#wmAnglePresets`；命名区新增 `#namePlaceholderChips`。
- CSS：新增 `.placeholder-chips/.placeholder-chip`、`.angle-presets/.angle-preset-btn(.is-active/:disabled)`、`.queue-dedupe-btn`，全部使用既有 CSS 变量，深色模式由变量适配。
- JS 缓存/状态：`el` 新增 `resultSort/wmPlaceholderChips/namePlaceholderChips/wmAnglePresets`；`state` 新增 `resultSort:'order'`；新增 `RESULT_SORT_STORAGE_KEY` 与 `load/saveResultSortPreference()`（白名单 6 值、try/catch）。
- 排序与统计：`getVisibleResults()` 增加 5 种排序分支（order 原样；名称 `localeCompare('zh-Hans-CN',{numeric,sensitivity:'base'})`；体积/耗时降序；failFirst 失败在前，依赖 Array.sort 稳定性）；`renderResults()` 结果行加 `role=listitem`、复选框 aria 改 `result.selectAria`、`#resultStats` 字节归约改用 `visibleResults`（批次总耗时仍取 `runStartedAt/runFinishedAt`，保持批次总览语义）。
- 运行态：`updateRunState()` 运行中禁用 `#resultSort` 与角度预设按钮（与既有 resultFilter/resultSearch 一致）。
- 录入效率：新增 `insertAtCursor()`（setRangeText + input 事件，含降级与异常兜底）；`bindEvents()` 为两个 chips 容器与角度预设容器绑定事件委托；角度点击写值后派发 input。
- 体检去重：`renderQueueHealth()` 重复组内非运行态渲染 `#queueDedupeBtn`（**补设 `dedupeBtn.id='queueDedupeBtn'`，见第 4 节修复 3**）；新增 `dedupeDuplicateSelection()`（指纹分组→name 映射 id→全空/已有勾选两分支→收尾渲染+`setStatus`）。
- 启动序列：`state.resultSort` 加载并回填 `#resultSort`。
- i18n：zh/en 字典同步新增 result.sort*（8 键）、result.selectAria、wm.placeholder*/anglePreset*（4 键）、name.placeholder*（2 键）、queue.dedupe*（4 键），键集合一致。

## 3. 关键技术决策

1. **A 统计口径**：`#resultStats`（总输出字节）改为基于当前筛选+排序后的 `visibleResults`，使筛选/排序后统计与可见结果一致；`#resultSummary` 成功/失败/跳过计数仍基于全量 `state.results`，不改变批次总览。默认 order 路径下 `visibleResults` 即全量筛选结果，与 v1.22 行为等价（无筛选时字节合计不变）。
2. **F 去重语义确定性**：`getProcessingFiles()` 在“无任何勾选”时会回退全部文件，因此全空态下按钮必须建立显式 `selectedFiles`（所有非重复文件 + 每组首个置 true，重复组其余不置位），才能让被取消的重复项真正不参与生成；已有勾选态则只处理重复组（每组首个确保勾选、其余取消），不动用户对非重复文件的选择。全程只改勾选、可逆，不触碰文件本体。
3. **E 插入走事件链路**：chips 不直接写 `value`，而是 `setRangeText` 后派发 `input`，复用 `onParamChange` 的校验、持久化、预览刷新，避免绕过校验；textarea/input 均支持 `setRangeText`，并保留降级分支。
4. **G 复用既有参数链路**：角度预设只负责写 `#wmAngle.value` 并派发 input/change，`onParamChange` 已绑定 wmAngle，`updateSample()` 末尾统一调用 `syncAnglePresetActive()`，无需在多处挂钩；手动输入匹配角度时也会高亮，不匹配时无高亮。
5. **C 不重复造轮子**：核查发现 `#resultSummary` 在 v1.22 已带 `aria-live="polite"`，删除原计划的 G3 改动，避免无意义补丁。

## 4. 测试驱动的偏差与修复（真实记录）

1. **apply 事务拦截**：首次执行在 `html-summary-live` 组命中 0（伪缺口，见决策 5），脚本整体退出未写回，主文件 SHA 保持 `a9ec0f05…`；删除该组后 34 组成功。
2. **A 持久化测试等待（测试侧）**：专项 E2E 首轮 18/20，reload 后结果工具栏随结果区隐藏，`wait_for_selector('#resultSort')` 默认等 visible 超时；改为 `wait_for_function` 等待元素 attached 且 6 个 option 就绪后读 value，通过。产品启动回填逻辑无需改动。
3. **F 按钮漏 id（产品缺陷）**：首轮 F 等待 `#queueDedupeBtn` 超时；`diag-f.py` 诊断显示体检已检出重复组、按钮文案已在 DOM，但 `renderQueueHealth` 创建按钮时漏写 `id`，id 选择器找不到。补 `dedupeBtn.id='queueDedupeBtn'` 后专项 23/23 通过；修复后静态检查与全部回归复跑通过。

## 5. 配套测试债 B 的处置

v1.22 顺延的“协作式取消确定性慢夹具 E2E”本轮评估：smoke 回归 `regression-smoke-v121.py` 第 205–232 行已用 `Converter.fileToCanvases` 1200ms 延迟慢夹具在处理中点击 `#cancelRunBtn`，断言 `#cancelRunBtn` 隐藏、`#statusText` 含“已停止”、至少 1 个成功下载链接、`.result-fail` 为 0、无 pageerror，本轮 `SMOKE_TEST_PASSED`。独立可控 pending Promise 夹具的增量主要是精确时序，边际价值有限且存在 pending 释放/悬挂稳定性风险，按方案预案**继续顺延至 v1.24**，不强行新增、不伪造通过。

## 6. 验证与证据（详见 verification-report.md）

- 静态检查：14 个内联 script 块 `node --check` 全过、真实标签零外链、符号齐全、版本 5 处无残留；`=== STATIC CHECK PASS ===`。
- 专项 E2E：`e2e-v123-results-queue-wm-a11y.py` **23/23 PASS**（V/G/E/C/A/F/Z），无 pageerror、无外部请求。
- 全量回归（/tmp 副本适配，未改历史归档）：smoke `SMOKE_TEST_PASSED`；edge 4/4；v116 34/34；v119 38/38；v120 41/41。
- 测试夹具 `/tmp/pdf-encrypt-check/sample-text.pdf` 跨天丢失，reportlab 重建 1,487 B 后 edge/v116 通过（测试环境恢复，非产品缺陷）。

## 7. 归档、备份与回滚

- 版本目录：`upgrade-versions/versions/v1.23.0/`（upgrade-plan.md、implementation-notes.md、verification-report.md、manifest.json、全角 `readme-（v1.23.0）.md`、专项 E2E 与输出、static-check、apply-v123.py、regression/、evidence/、code-snapshot.tar.gz）。
- 版本化 HTML：项目根 `pdf-watermark-tool_v1.23.0.html`（= 主文件 SHA `fbf21287…`）；工作主文件保持为最新成功版本。
- 全角 README 双写：项目根 `readme-（v1.23.0）.md` 与版本目录同名副本。
- Windows F 盘备份：云端归档后切换 MYREMOTEPC 下载并 `Get-FileHash` 校验，结果如实写入 run-log `local_backup`（见当次 run 记录）。
- 回滚：用 `pdf-watermark-tool_v1.22.0.html`（SHA `a9ec0f05…`）覆盖主文件；或用 v1.22 版本目录 `code-snapshot.tar.gz` 恢复。纯前端单文件改动，无数据库/服务端迁移；新增 localStorage 键为纯展示偏好，旧版本忽略，回滚无需清理。

## 8. 遗留问题

- 体检重复项文件行 warning 带“解析失败：”前缀（v1.15 既有文案问题，非本次引入），列入后续候选 I（体检定位/文案优化）。
- B 确定性 pending 取消 E2E 顺延 v1.24；D/Q/K/M/N 等落选候选可在后续周期重新评估。
- 既有边界延续：图片型 PDF 文字不可选；浏览器端 pdf-lib 权限密码静默忽略（UI 已说明）。
