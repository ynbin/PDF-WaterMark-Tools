# v1.27.0 实施记录（第二周期第 6 次定时触发，全局 trigger_number=13）

- 触发时间：2026-12-11 23:04（Asia/Shanghai，周五），执行环境：云主机 vm（linux）。
- 基线：v1.26.0 工作主文件 `pdf-watermark-tool.html`（3,488,595 B，SHA-256 `640264ab538a68fbd1abafc0f71ad734d1d787e7a313b0cd991a93bc19c0af23`），与 `pdf-watermark-tool_v1.26.0.html` 完全一致；基线完好，未回退 v1.5。
- 最终产物：`pdf-watermark-tool.html` / `pdf-watermark-tool_v1.27.0.html`，3,507,811 B，SHA-256 `d8b9d0d290c138f395cb92e65ae7e58d71b6bdb698fcd1956bbe9f2865e4951e`。

## 1. 候选发散与取舍

本轮在实施前发散 12 个互不重复候选（覆盖实用功能、体验/创意效率、健壮性/可测试性/可维护性），按统一权重评分（用户价值 25、可行性 20、低回归风险 15、低维护成本 10、可测试性 10、安全合规 10、易回滚 5、工作量收益 5；风险/成本/难度类越低越好）。最终入选总分最高且在单文件离线约束下可安全完成的 5 项：

| 编号 | 方案 | 总分 | 入选理由 |
|---|---|---|---|
| P | 运行历史单条删除 + 历史 CSV 导出 | 90 | 历史只有 JSON 整体导入导出，缺单条治理与表格分析；纯本地、可测、易回滚 |
| Q | 结果详情一键复制 SHA/输出名 | 88 | 详情已有 SHA/文件名但需手动选择，复制是高频收尾动作；复用剪贴板封装，风险低 |
| N | 配置导入预览确认 + 字段级校验 | 87 | 原导入直接 applyConfig，误导入无闸门；预览+校验显著降低误操作，纯前端 |
| X | 队列批量清理已成功源文件 | 82 | 批量成功后队列残留占用视觉与状态；只清队列条目、不删磁盘/结果，安全边界清晰 |
| J | 水印预览当前页导出 PNG | 82 | 预览 canvas 已存在，toDataURL 即可导出，创意效率高；headless 可下载校验 |

落选/顺延：R（预览整组截图导出，与 J 同分但 headless 可测性弱、范围更大，顺延）；M（协作式取消慢夹具，v1.26 已顺延，本轮继续）；L/A/D/T/F 等因价值、风险或与既有能力重叠落选，评分与理由详见 `upgrade-plan.md`。入选方案强相关度低，按“一个版本内组合实施、逐项可运行可验证”执行，未拆成多个版本。

## 2. 实际改动（小步事务补丁，证据在 evidence/）

补丁脚本（均为“全部锚点计数断言通过后才一次性写回”的事务式）：

1. `evidence/apply-v127-1-html-i18n.py`：版本号 v1.26.0→v1.27.0（13 处）；新增 P 历史 CSV 按钮、Q 详情文件名/SHA 复制按钮与 span 结构、N 配置预览弹窗 DOM、X 清理按钮、J 预览导出按钮；新增 v1.27 CSS（历史删除按钮、详情复制 dd、配置预览列表/状态徽标、移动端适配）；zh/en 各新增 33 个 i18n 键。
2. `evidence/apply-v127-2-js.py`：el 缓存新增 19 个节点；Q 详情输出名改写 span；P 历史行内删除按钮渲染 + `deleteHistoryRecord`/`exportRunHistoryCsv`；N `importConfigFile` 改为 `openConfigPreview` 闸门 + `buildConfigPreview/openConfigPreview/closeConfigPreview/confirmConfigImport`；X `getSucceededSourceNameSet/cleanSucceededQueueFiles`；J `exportPreviewPng`；Q `copyDetailField`；bindEvents 五组绑定；Esc 优先关闭配置预览弹窗。
3. `evidence/apply-v127-3-wire-keys.py`：把 `config.previewOk/Warn/Error/Missing` 接入预览行状态徽标（缺失段用独立 `missing` 状态），把 `file.cleanDoneTitle` 接入按钮 `data-i18n-title`，消除死键并补齐国际化 tooltip。

### 关键实现决策

- **P CSV**：带 UTF-8 BOM（`\uFEFF`）保证 Excel 正确识别中文；11 列固定表头，单元格经既有 `csvEscape` 转义；文件名 `run-history_<stamp>.csv`；空历史走 `history.csvEmpty` 警告而非下载空文件。删除走事件委托（`#historyList` 上监听 `.history-delete-btn`），`data-id` 匹配 `state.history[].id`，`confirm` 后 `splice + persistRunHistory + renderRunHistory`。
- **Q 复制**：详情弹窗内 SHA 容器由 `<dd id="detailSha256">` 改为 `<dd class="detail-sha256 detail-copy-dd"><span id="detailSha256">…</span><button id="detailCopyShaBtn">`，保留 `el.detailSha256` 指向 span，既有 `populateResultDetail` 无需改 SHA 赋值；输出名同理新增 `#detailOutputNameText`，populate 改为写 span。复制内容取自 `state.detailResult`，空值警告，失败复用 `status.errorCopyFailed`。
- **N 预览闸门**：`buildConfigPreview` 复用 `normalizeWmSettings`/`normalizeNameSettings` 与 `CONFIG_SCHEMA`（=1），schema/app 不符或水印/命名归一化失败时 `valid=false`，确认按钮禁用；语言/DPI/水印/命名/自定义预设分段展示，缺失可选段仅 warn 不阻断（与 `applyConfig` 对缺段的容忍一致）。确认时先捕获 `state.pendingConfig` 再关闭弹窗，随后 `applyConfig(data)`，异常落入既有 `config.errorInvalid`。
- **X 清理边界**：仅以成功结果 `sourceName` 与队列 `file.name` 精确匹配（不做 basename 模糊匹配，避免不同目录同名误删）；只移除 `state.files` 条目、释放 `blob:` objectURL、清理 `state.selectedFiles`，随后刷新 `renderFileList/renderQueueHealth/updateNamePreview/schedulePreview/updateRunState/updateSteps`；**不调用任何磁盘删除 API，不触碰 `state.results` 与已下载产物**。运行中 `state.running` 直接返回。
- **J PNG**：取 `#previewStage canvas`（预览渲染产物，非外部图片，canvas 未被污染），`toDataURL('image/png')` 后用临时 `<a download>` 触发；无 canvas 时警告。无文件时 `#previewControls` 本就 `hidden`（既有逻辑），空态守卫为防御性代码。
- **i18n**：zh/en 各 +33 键（517→550），静态门禁校验键集合一致与引用完整；新增按钮均带 `data-i18n`，动态文案走 `tr()`。

## 3. 验证中发现并处理的问题（真实记录）

- 阶段 1 补丁首次运行 N 弹窗锚点因缩进不匹配计数为 0，脚本事务中止、文件未写回；改用唯一的 `#globalError` 段落作为插入锚点后成功。
- 静态检查首跑报 `missing symbol: class="history-delete-btn"`：该类名在 JS 中以 `className=` 赋值而非 HTML 属性，修正断言为 `history-delete-btn` 后 PASS。
- 专项 E2E 首轮 33/37：3 处 `wait_for_function` 把 `arg` 作位置参数传入（本版 Playwright 该参数为 keyword-only），改为 `arg=[substr]`；J 空态在无文件时按钮位于 `hidden` 容器内，Playwright 真实点击超时，改为 JS 派发 `.click()` 验证防御守卫。修复后 41/41，**产品代码未因 E2E 失败改动**。
- 全量回归首轮 v1.16 两脚本（e2e-v116.py、e2e-v116-edge.py）EXIT=1，报 `FileNotFoundError: /tmp/pdf-encrypt-check/sample-text.pdf`：该夹具随云主机 /tmp 重启被清空，属测试环境夹具缺失，非 v1.27 产品回归；用 reportlab 重建 3 页样本 PDF 后复跑，edge 4/4、v116 34/34 通过。其余 5 个脚本首轮即通过。

## 4. 偏差与遗留

- 未实现 R（预览整组截图）、M（协作式取消慢夹具）等顺延候选，均记录在 upgrade-plan.md / CHANGELOG。
- X 仅做精确 `sourceName` 匹配；若历史结果的 sourceName 与当前队列文件名因重命名策略不一致而无法匹配，该条目不会被清理（保守不误删），用户可手动清空。
- J 导出的是当前预览 canvas 的 PNG（含水印叠加的预览位图），不是原始 PDF 页面；高清导出受预览缩放与 canvas 分辨率限制。
- 未执行 Git commit/tag（项目无 Git 仓库），按既有流程用 `version_store.py snapshot` 生成 code-snapshot.tar.gz；未执行 git push、生产发布、删除用户数据、支付、凭据修改或对外发送。
- 本地 Windows F 盘备份在云端归档完成后单独执行，结果以 run-log.json `local_backup` 为准（见验证报告与最终汇报）。
