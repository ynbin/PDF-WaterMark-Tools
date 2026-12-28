# 图片型PDF水印工具_离线版 v1.23.0 升级方案

- 基线：v1.22.0（工作主文件 `pdf-watermark-tool.html`，SHA-256 `a9ec0f056e418d497817e0d2ea5e7ffe077381dcd33c82f81e5c2ba3bada11d6`，3,415,516 B；与 `pdf-watermark-tool_v1.22.0.html` 同 SHA）
- 日期：2026-12-07（Asia/Shanghai），实际 23:06 启动（23:00 窗口）
- 触发：第二个 7 天周期第 2 次定时触发（cycle-local=2，全局 trigger_number=9）；以最新成功版本 v1.22.0 为基线，不回退、不覆盖历史版本。
- 主题：**结果排序与队列去重、水印/命名录入效率、结果区无障碍增强包**（组合 5 个入选方案，强相关项合并为同一版本主题，逐项可运行、可验证）。

## 1. 目标与范围

### 1.1 必做（In Scope，5 个入选方案，按总分排序）

1. **A 结果列表排序 + 筛选统计联动**（实用功能/效率，89 分）
   - 结果工具栏 `#resultFilter` 旁新增 `#resultSort` 下拉：`order` 生成顺序（默认）/ `nameAsc` 名称 A–Z / `nameDesc` 名称 Z–A / `sizeDesc` 体积大→小 / `durationDesc` 耗时多→少 / `failFirst` 失败优先。
   - 新增 `state.resultSort`（默认 `order`）与持久化键 `wb-image-pdf-result-sort-v1`，仿 `resultFilter` 的 load/save/启动回填；`getVisibleResults()` 在状态+搜索筛选后按 `state.resultSort` 稳定排序（`order` 保持原数组顺序；名称用 `localeCompare(..., 'zh-Hans-CN', {numeric:true, sensitivity:'base'})`，与文件队列排序一致）。
   - `renderResults()` 的 `#resultStats`（总输出字节/总耗时）改为基于当前 `visibleResults` 计算，使筛选/排序后统计与可见结果一致；`#resultSummary` 成功/失败/跳过计数仍基于全量 `state.results`，不改变批次总览语义。
   - 运行中禁用 `#resultSort`（与 `#resultFilter/#resultSearch` 一致，避免结果追加时重排困惑），`updateRunState()` 增加禁用逻辑；切换排序触发 `renderResults()`。
   - 新增 zh/en 文案与 `aria-label`。

2. **E 水印与命名模板占位符点击插入助手**（创意效率，89 分）
   - 水印文字 `#wmText`（textarea）下方新增 `#wmPlaceholderChips`：`{date} {time} {index} {original} {name}`（与 v1.22 K 白名单一致）。
   - PDF 命名模板 `#pdfNameTemplate`（input）下方新增 `#namePlaceholderChips`：`{original} {name} {ext} {date} {time} {index} {wm}`（与命名模板既有占位符一致）。
   - 通用 `insertAtCursor(input, token)`：聚焦控件、用 `setRangeText(token, start, end, 'end')` 在光标处插入（支持 input/textarea），随后派发 `input` 事件，复用既有 `onParamChange`/`validate`/持久化/预览链路；不直接写 value 绕过校验。
   - 事件委托绑定在两个 chips 容器上（`closest('button[data-insert]')`），容器与按钮加 `aria-label/title`；chips 仅在对应控件可用时可点（运行中随控件 disabled，容器 `aria-disabled` 可选）。
   - 纯前端、无外部资源；zh/en 仅容器标题/aria 文案，按钮文本即占位符本身。

3. **C 结果区无障碍增强**（无障碍/体验，89 分）
   - 结果行勾选框 `.result-select` 的 `aria-label` 由固定 `tr('result.selectAll')`（“全选成功项”，无法区分结果）改为 `tr('result.selectAria', { name: item.name })`，屏幕阅读器可区分每行。
   - `#resultList` 加 `role="list"`，每个 `.result-row` 加 `role="listitem"`，形成列表语义。
   - `#resultSummary` 加 `aria-live="polite"`（批次完成/筛选变化时播报摘要）；`#resultFilterCount` 已有 `aria-live`，保持。
   - 新增 zh/en `result.selectAria` 键；不改变视觉布局。

4. **G 水印角度快捷预设条**（体验/效率，87 分，与 E 同属“水印录入效率”子主题）
   - 在水印角度字段 `#wmAngle` 内新增 `#wmAnglePresets` 快捷条：`0° / 45° / -45° / 90°` 四个按钮（`data-angle`），点击写入 `#wmAngle.value` 并派发 `input` 事件（复用 `onParamChange`→持久化+预览）。
   - 轻量 active 态：点击后高亮当前按钮；新增 `syncAnglePresetActive()` 在 `onParamChange`/`restoreWmSettings` 后按当前值同步 `is-active`（手动输入匹配角度时也高亮，不匹配时无高亮）。
   - 按钮带 `aria-label`（如“设为 45 度”）与 `aria-pressed`；运行中随 `#wmAngle` 禁用（容器加 `inert`/按钮 disabled 由 `updateRunState` 统一处理，实施时取改动更小者）。

5. **F 队列体检重复内容一键去重勾选（不删文件）**（健壮性/效率，84 分）
   - 复用 v1.15 已有的内容 SHA-256 指纹（`inspectQueue()` 写入 `state.queueHealth.items[].fingerprint`），在 `renderQueueHealth()` 的重复组汇总项内新增 `#queueDedupeBtn`（仅 `duplicateGroups>0` 且非运行中显示）。
   - 新增 `dedupeDuplicateSelection()`：从 `state.queueHealth.items` 聚合 `fingerprint → [name]`（仅重复组），映射到 `state.files` 的 `id`；
     - 若当前 `selectedFiles` 全空（默认态，`getProcessingFiles` 会回退全部）：把“所有非重复文件 + 每组首个”设为勾选、重复组其余取消勾选，建立显式选择集合，确保被取消的重复项不参与生成；
     - 若已有勾选：仅处理重复组——每组首个确保勾选、其余取消，不动用户对非重复文件的既有选择。
   - **只改勾选状态，绝不删除/移动/重命名任何文件**；操作后 `renderFileList()`、`updateSelectAllFilesState()`、`updateNamePreview()`、`updateRunState()`、`renderQueueHealth()` 收尾，并 `setStatus` 提示已取消 N 个重复项的勾选（可随时手动重新勾选，可逆）。
   - 按钮 `title` 明确“仅调整勾选，不会删除文件”；新增 zh/en 文案与完成提示。

### 1.2 配套测试债（不占 5 方案名额，轻量尝试）

- **B 协作式取消确定性 E2E（v1.22 顺延债）**：新增 `e2e-v123-cancel-deterministic.py`，在测试会话内 monkey-patch `window.Converter.fileToCanvases` 为可控 pending（不改产品源码），精确制造“处理中点击停止”窗口，断言取消/已停止态、`runBtn` 恢复、0 成功结果、无未捕获 pageerror，重复稳定。若实施中确认无法在不改产品前提下稳定验证，则按预案记录顺延 v1.24，不强行交付、不伪造通过。

### 1.3 不做（Out of Scope，避免扩散）

- 不做 v1.20/v1.21 多次顺延的 `bindEvents`/`onParamChange`/`generate` 拆分与 el/state 模块化（大重构，建议先建 Git 与单元测试）。
- 不改变 AES-256/权限位/随机 owner 密码底层实现（v1.20 41/41、v1.21 17/17、v1.22 回归全绿）；本版本不新增任何密码持久化。
- 不做每文件独立水印（M，范围过大，继续顺延）、统一纸张 A4/Letter（H，版式风险，继续顺延）、ZIP 加密（既有安全边界）、系统主题跟随（与 v1.18“无手动选择默认浅色”既定决策冲突，剔除）。
- 不修改 `upgrade-versions/` 下任何历史版本目录（v1.22 及以前归档不可变）；回归仅在 `/tmp/v123-build/` 副本适配。
- 不创建/修改定时任务、不 git push、不发布、不删除用户数据、不对外发送。

## 2. 候选发散与统一评分（12 项，权重合计 100）

评分维度与权重：用户价值 25、可行性 20、低回归风险 15（风险越低分越高）、低维护成本 10、可测试性 10、安全合规 10、易回滚 5、工作量收益 5。

| # | 候选 | 类型 | 用户价值25 | 可行性20 | 低风险15 | 低维护10 | 可测试10 | 安全10 | 易回滚5 | 工作量5 | 总分 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 结果列表排序 + 筛选统计联动 | 实用/效率 | 20 | 19 | 14 | 8 | 9 | 10 | 5 | 4 | **89** | 入选 |
| E | 水印/命名占位符点击插入助手 | 创意效率 | 18 | 19 | 14 | 9 | 9 | 10 | 5 | 5 | **89** | 入选 |
| C | 结果区无障碍（复选框名称/live/list 语义） | 无障碍 | 15 | 20 | 15 | 10 | 9 | 10 | 5 | 5 | **89** | 入选 |
| G | 水印角度快捷预设条 | 体验/效率 | 14 | 20 | 15 | 10 | 8 | 10 | 5 | 5 | **87** | 入选 |
| F | 体检重复内容一键去重勾选（不删文件） | 健壮/效率 | 18 | 17 | 13 | 8 | 9 | 10 | 5 | 4 | **84** | 入选 |
| K | 水印文字字符计数 | 体验 | 9 | 20 | 15 | 10 | 8 | 10 | 5 | 5 | 82 | 落选：`maxlength=120` 已硬限制，计数增量低、与现有提示重叠 |
| I | 体检预警项“定位到队列行” | 效率 | 13 | 17 | 14 | 8 | 8 | 10 | 5 | 4 | 79 | 落选：与 F 同属体检可操作化，F 已优先增强；顺延 |
| M | 运行历史单次摘要复制 | 效率 | 10 | 18 | 14 | 9 | 8 | 10 | 5 | 4 | 78 | 落选：与结果 CSV/诊断复制重叠，独特性低 |
| D | 配置导入原子校验与分段归一 | 健壮性 | 15 | 16 | 12 | 7 | 9 | 10 | 5 | 3 | 77 | 落选：合法配置导入路径稳定（v1.8 起 smoke 覆盖），提交顺序重构回归风险/性价比偏低，顺延 |
| Q | ZIP 条目按名称排序选项 | 实用 | 12 | 17 | 13 | 8 | 8 | 10 | 5 | 4 | 77 | 落选：ZIP 顺序当前跟随队列、扁平化与 manifest 已完善，增量有限 |
| B | 协作式取消确定性慢夹具 E2E | 可测试性 | 9 | 15 | 15 | 8 | 10 | 10 | 5 | 3 | 75 | 落选功能名额；作为 v1.22 顺延配套测试债轻量尝试（见 1.2） |
| N | 移动端结果操作触控增强 | 体验 | 11 | 15 | 12 | 7 | 7 | 10 | 5 | 3 | 70 | 落选：v1.10 触控优化、v1.18 移动浅色/布局已覆盖，增量风险中 |

> 剔除（不列为候选，避免凑数）：CSV BOM（v1.8 起 `\uFEFF` 已存在）、存储写入容错（wm/name/history 持久化均已有 try/catch）、系统主题跟随（与 v1.18 默认浅色决策冲突）、结果失败诊断复制（v1.9 已实现）、水印预览占位符渲染（v1.22 K 已实现）、ZIP 中文编码（内联 MiniZip 已处理且历史验证不乱码）。

入选组合说明：A/F/G 覆盖实用效率与健壮安全（F 只改勾选、可逆、不删数据），E 覆盖创意录入效率，C 覆盖无障碍；全部为纯前端、单文件离线、可 file:// E2E 验证、不触碰加密底层。E 与 G 同属“水印/命名录入效率”子主题，A/C 同属“结果区体验”子主题，整体构成连贯的「结果与队列效率 + 录入效率 + 无障碍」增强包。

## 3. 精确改动设计（实施时以唯一字符串断言补丁，禁止裸替换）

> 行号以 `grep -n`/Read 为准（Python `splitlines()` 与 grep 存在特殊换行偏移，禁止用其行号定位）；补丁脚本 `evidence/apply-v123.py` 记录每组命中数，任一不符即整体不写回。

- P01 版本号：主文件内 `v1.22.0` 共 4 处运行值（`#appVersion`、`recordRunHistory` fallback、`buildZipEntries` manifest fallback、另一处 fallback），全部替换为 `v1.23.0`；无注释命中。
- P02 HTML 结果工具栏：在 `#resultFilter` 的 `</select>` 后、`#resultSearch` 前插入 `#resultSort` select（6 个 option，`data-i18n` + `aria-label`）；`#resultSummary` 加 `aria-live="polite"`；`#resultList` 加 `role="list"`。
- P03 HTML 水印区：`#wmAngle` 字段内 `<em class="err" id="err-angle">` 前插入 `#wmAnglePresets`（4 个 button）；`#wmText` 字段 `</textarea>` 后、`<small data-i18n="wm.textHint">` 附近插入 `#wmPlaceholderChips`（5 个 button）。
- P04 HTML 命名区：`#pdfNameTemplate` 字段 `<em class="err" id="err-pdfNameTemplate">` 前插入 `#namePlaceholderChips`（7 个 button）。
- P05 CSS：新增 `.placeholder-chips/.placeholder-chip`、`.angle-presets/.angle-preset-btn(.is-active)`、`.queue-dedupe-btn` 样式，使用既有 CSS 变量（`--sheet/--rule/--ink/--seal/--paper`），直角实线等宽风格，深色模式由变量自动适配；不硬编码与主题冲突的颜色。
- P06 el 缓存：在 `var el = {...}` 内新增 `resultSort/resultSortCount?/wmPlaceholderChips/namePlaceholderChips/wmAnglePresets`（`queueDedupeBtn` 为动态节点，不进 el 缓存，用事件/局部引用）。
- P07 state：`state` 增加 `resultSort: 'order'`。
- P08 偏好：新增 `RESULT_SORT_STORAGE_KEY='wb-image-pdf-result-sort-v1'`、`loadResultSortPreference()`（白名单 6 值，非法回退 order）、`saveResultSortPreference()`（try/catch）；启动序列在 `state.resultFilter` 回填后加载并回填 `#resultSort`。
- P09 `getVisibleResults()`：筛选+搜索后按 `state.resultSort` 排序（order 原样；nameAsc/nameDesc 用 zh-Hans-CN numeric；sizeDesc 用 `item.bytes?.length||0`；durationDesc 用 `item.durationMs||0`；failFirst 失败/跳过在前、成功在后，组内保持原序）。
- P10 `renderResults()`：① 结果行 `row.setAttribute('role','listitem')`；② `.result-select` aria-label 改 `tr('result.selectAria',{name:item.name})`；③ `#resultStats` 字节/耗时改为基于 `visibleResults` 归约（无可见项时为 0）；④ 排序变化后 `renderResultFilterCount` 已在末尾调用，保持。
- P11 `updateRunState()`：增加 `if (el.resultSort) el.resultSort.disabled = state.running;`；`#wmAnglePresets` 按钮在运行中禁用（通过容器内按钮 `disabled` 同步，或在 updateRunState 遍历，取改动更小者）。
- P12 占位符插入：新增 `insertAtCursor(input, token)`；`bindEvents()` 内为 `el.wmPlaceholderChips`、`el.namePlaceholderChips` 绑定 click 委托；点击后 `input.focus()`、`setRangeText`、派发 `new Event('input',{bubbles:true})`。
- P13 角度快捷条：新增 `syncAnglePresetActive()`（按 `el.wmAngle.value` 匹配 `data-angle` 切换 `is-active`/`aria-pressed`）；`bindEvents()` 内为 `el.wmAnglePresets` 绑定 click 委托，写入值并派发 input；在 `onParamChange()` 末尾与 `restoreWmSettings()` 后调用 `syncAnglePresetActive()`。
- P14 体检去重：`renderQueueHealth()` 重复组 `duplicateLi` 内追加 `#queueDedupeBtn`（非运行中），点击调用 `dedupeDuplicateSelection()`；新增该函数（指纹分组→name 映射 id→按“全空/已有勾选”两分支设置 `state.selectedFiles`→收尾渲染+提示）；`renderQueueHealth()` 末尾根据是否存在重复组与运行态决定按钮显隐（每次重建，直接绑定 click，避免委托泄漏）。
- P15 i18n：zh 字典（3313 起）与 en 字典（3739 起）同步新增 `result.sortLabel/sortAria/sortOrder/sortNameAsc/sortNameDesc/sortSizeDesc/sortDurationDesc/sortFailFirst`、`result.selectAria`、`wm.placeholderLabel/placeholderInsert`、`name.placeholderLabel/placeholderInsert`、`wm.anglePresetLabel/anglePresetAria`、`queue.dedupeBtn/dedupeTitle/dedupeDone/dedupeNoDuplicate`；zh/en 键集合必须一致。
- P16 页面内版本标识/CHANGELOG/根 README/全角 README/run-log/schedule-plan 按归档流程更新（record 后）。

## 4. 验收标准

### 4.1 新增专项 E2E `e2e-v123-results-queue-wm-a11y.py`（Playwright + Chromium，file://，显式 none 加密）

1. **版本/离线**：`#appVersion==='v1.23.0'`；全程无 http(s) 外部请求、无 pageerror。
2. **A 结果排序**：生成 ≥3 个不同大小/名称的小 PNG/PDF 结果；`#resultSort` 存在且默认 order；切 nameAsc 后 `.result-row .result-name` 文本顺序按名称升序；切 sizeDesc 后顺序按输出字节降序（通过 hook 或结果行 data 属性/CSV 不易取字节，可断言名称顺序与下拉值、且无报错；size/duration 排序用注入结果或 hook `renderResults` 数据，实施时取可稳定断言者）；刷新后排序偏好持久化；运行中下拉禁用（静态/代码守卫覆盖，运行时行不可聚焦可不做 DOM 断言）。
3. **E 占位符助手**：聚焦 `#wmText`，点 `{date}` chip，value 含 `{date}`；聚焦 `#pdfNameTemplate`，点 `{index}` chip，value 含 `{index}`；点击后触发 input 事件（无 pageerror，命名预览更新）。
4. **C 结果无障碍**：生成至少 1 个结果后，`.result-select` 的 `aria-label` 包含该结果输出文件名；`#resultList` 有 `role="list"`、`.result-row` 有 `role="listitem"`；`#resultSummary` 有 `aria-live="polite"`。
5. **G 角度快捷条**：点 `-45°` 按钮后 `#wmAngle.value==='-45'` 且该按钮 `is-active`/`aria-pressed=true`；点 `90°` 后值为 `90`；预览无 pageerror。
6. **F 体检去重**：上传两个字节相同、文件名不同的 PDF（reportlab 生成同内容）+ 一个不同内容文件；点“体检队列”，等待 `#queueDedupeBtn` 出现；点击后断言重复组仅首个在 `state.selectedFiles` 为 true、其余为 false（通过页面暴露的状态或复选框 checked），且文件仍在队列（`#fileList` 行数不变，未删除）；`#fileList` 行数与上传数一致。
7. 全程无外部请求、无 pageerror；E2E 不打印/归档真实随机密码（显式 none）。

### 4.2 配套 B（若稳定）

- `e2e-v123-cancel-deterministic.py`：pending `fileToCanvases` 窗口内点停止，断言取消态/按钮恢复/0 成功/无 pageerror，重复 2 次稳定；不稳定则记录顺延，不阻塞 v1.23 归档。

### 4.3 回归（/tmp 副本适配，不改 upgrade-versions 历史归档）

- 静态：全部内联 `<script>` 块 `node --check` 通过；零外部 http(s) script/link；HTMLParser 静态检查；版本号 4 处 v1.23.0、残留 v1.22.0 0 处。
- smoke（v1.21 脚本副本，版本断言改 v1.23.0，取消段沿用既有注入适配）、edge 4/4、v1.16 主回归 34/34、v1.19 38/38、v1.20 41/41；加密夹具 `/tmp/pdf-encrypt-check/sample-text.pdf` 若跨天丢失则用 reportlab 重建（仅测试夹具，非产品改动）。

### 4.4 安全与隐私红线

- 本版本不改动加密实现、不新增密码持久化；E2E 显式 none 模式，未产生真实随机密码；含明文密码的临时产物仅落 `/tmp/v123-build/`，不归档。
- F 只调整勾选状态，不删除/移动/重命名用户文件；不删除用户原始文件、不 git push、不发布、不对外发送、不支付、不改凭据。

## 5. 回滚

- 补丁前基线 `/tmp/v123-build/before-v123.html`（= v1.22.0，SHA `a9ec0f05…`）。
- 版本化交付副本 `pdf-watermark-tool_v1.22.0.html` 同 SHA，可直接覆盖主文件回滚。
- v1.23.0 record 成功后版本目录不可变；如需回退，用 v1.22.0 副本覆盖主文件并在 run-log 记录。
- 新增 localStorage 键 `wb-image-pdf-result-sort-v1` 为纯展示偏好，回滚后旧版本忽略该键，无数据迁移。

## 6. 归档与交付（record 后执行）

1. `version_store.py record v1.23.0`（脚本本轮已重读；plan/notes/report 先写临时文件传入）；版本目录含 upgrade-plan.md、implementation-notes.md、verification-report.md、manifest.json、全角 `readme-（v1.23.0）.md`、专项 E2E 与脱敏 output、static-check、evidence/apply-v123.py、regression/、code-snapshot.tar.gz。
2. 全角 README 根目录与版本目录双写；CHANGELOG 顶部追加；根 README.md 同步版本表/SHA/字节/功能叙述。
3. run-log.json 追加第 9 条定时 run（trigger_number=9、cycle=2、cycle-local=2、version=v1.23.0、candidate_count=12、selected_schemes=[A,E,C,G,F]、local_backup 记录 F 盘结果）；顶层 `completed_triggers=7` 为第一周期计数，不重置；`cycle_2.completed_count` 增至 2。
4. schedule-plan.json current/latest=v1.23.0、last_scheduled_run_at/version 更新；`scheduled_cycle_2` 记录第 2 次完成情况（不预写未来 runs）。
5. `snapshot --force` 重打代码快照（排除 upgrade-versions store）。
6. Windows F 盘备份：FileBatchUpload 产物 → 切 MYREMOTEPC 下载到 `F:\我的小程序\pdf-watermark-tool` → `Get-FileHash` 校验 HTML/README 与云端一致；离线/失败如实记录，不伪造。
7. present_files 交付：版本化 HTML `pdf-watermark-tool_v1.23.0.html`、全角 `readme-（v1.23.0）.md`、验证报告、实施记录。

## 7. 风险与缓解

- 结果排序改动 `getVisibleResults` 与 `renderResults` 统计：order 默认路径必须与 v1.22 等价（不排序、统计口径仅在可见集变化时改变）；由 smoke/v1.20/v1.19/v116 回归与专项排序 E2E 兜底。
- F 去重勾选在“全未选”默认态依赖建立显式 selectedFiles 才能让 `getProcessingFiles` 走选中分支：已在方案中用“全空→显式勾选保留项+非重复项”分支处理，并由 E2E 断言 `state.selectedFiles` 与 `#fileList` 行数不变。
- 占位符 chips 插入后必须走 input 事件而非直接改 value，避免绕过校验/持久化；E2E 断言命名预览/无 pageerror。
- 角度快捷条 active 态为纯展示同步，手动输入不匹配时不高亮，不影响值与生成。
- 体检指纹依赖 `crypto.subtle`（file:// 在 Chromium 视为安全上下文，v1.15 已验证）；失败时 `inspectQueue` 已有 try/catch 降级，F 按钮仅在 `duplicateGroups>0` 时出现，无指纹则不显示。
- 定时触发环境为云主机、无登录态依赖；项目为本地文件 + 云端归档，符合离线约束。
