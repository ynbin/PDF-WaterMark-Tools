# 图片型PDF水印工具_离线版 v1.27.0 升级方案

- 基线：v1.26.0（工作主文件 `pdf-watermark-tool.html`，SHA-256 `640264ab538a68fbd1abafc0f71ad734d1d787e7a313b0cd991a93bc19c0af23`，3,488,595 B；与 `pdf-watermark-tool_v1.26.0.html` 同 SHA，完整未损坏；补丁前干净副本 `/tmp/v127-build/before-v127.html`）。
- 日期：2026-12-11（Asia/Shanghai）23:00 窗口，23:04 启动。
- 触发：第二个 7 天周期第 6 次定时触发（cycle-local=6，全局 trigger_number=13）；以最新成功版本 v1.26.0 为基线，不回退、不覆盖历史版本。
- 主题：**历史数据管理、配置导入预检、结果复制效率、队列收尾与预览导出增强包**（组合实施评分最优 5 个方案 P/Q/N/X/J，逐项可运行、可验证）。
- 与并行支线的关系：本轮不登录 NAS；GitHub 上传支线（私有仓 `ynrencn/pdf-watermark-tool`）与本定时版本解耦，不在本轮执行 git push。

## 1. 目标与范围

### 1.1 必做（In Scope，5 个入选方案，按总分排序）

1. **P 运行历史单条删除 + 历史 CSV 导出**（数据管理/健壮，90 分）
   - 现状核实：`renderRunHistory()`（L6843）每行仅展示摘要，无单条操作；历史面板头部（L1701-1706）仅有导出 JSON（v1.26 B）、导入、清空（`clearRunHistory` L6892 带 confirm）；`state.history` 由 `loadRunHistory/persistRunHistory/recordRunHistory` 维护，字段仅摘要、不含密码。结果 CSV（`buildResultCsv` L7087）是“本次结果”数据域，与“跨批次运行历史”不同，不重复。
   - 实现：
     - HTML：历史头部在 `#exportHistoryBtn` 后新增 `#exportHistoryCsvBtn`（`btn btn-secondary btn-small`，`data-i18n="history.exportCsv"`）。
     - el 缓存新增 `exportHistoryCsvBtn`。
     - `deleteHistoryRecord(id)`：按 `String(id)` 在 `state.history` 定位，未命中直接返回；`window.confirm(tr('history.deleteConfirm'))` 确认后 splice、`persistRunHistory()`、`renderRunHistory()`、`setStatus('history.deleted')`；取消则不动。
     - `renderRunHistory()` 每行 `history-main` 后追加一个 `button.history-delete-btn`（`data-id`、`data-i18n="history.delete"`、`aria-label=history.deleteAria`）；在 `el.historyList` 上用事件委托（与 `el.resultList` 一致）绑定点击，避免逐行 addEventListener。
     - `exportRunHistoryCsv()`：复用 `csvEscape`，表头 `时间,版本,触发,成功,总数,失败,跳过,取消,输出字节,耗时毫秒,ZIP`；触发方式 `item.trigger==='retry'` 复用 `history.triggerRetry` 文案，否则 `history.triggerGenerate`；时间取 `finishedAt||startedAt`；`\uFEFF` BOM + CRLF，`downloadTextFile('run-history_<stamp>.csv', csv, 'text/csv;charset=utf-8')`；空历史给 `history.csvEmpty` 警告且不下载。
   - 安全：仅导出运行摘要（无密码/文件内容/Cookie）；删除仅作用于本机 `wb-image-pdf-run-history-v1` 键，不碰结果与磁盘文件。
   - 验证：预置 2 条历史刷新→面板 2 行；点首行删除并接受 confirm→剩 1 行且 localStorage 持久化；取消 confirm 不删除；点导出 CSV 监听 download，内容含表头与记录、无 password 字段；zh/en 文案无裸键。

2. **Q 结果详情一键复制 SHA-256 与输出文件名**（结果浏览效率，88 分）
   - 现状核实：详情弹窗（L1724-1741）`#detailOutputName`、`#detailSha256` 为纯文本 `<dd>`；`populateResultDetail()`（L8254）直接 `textContent=` 赋值；已有 `copyTextToClipboard()`（L8853，含 execCommand 兜底）与随机密码复制 `copyDetailRandomPassword`，但 SHA/输出名无复制按钮。
   - 实现：
     - HTML：输出名 `<dd id="detailOutputName">` 改为内含 `<span id="detailOutputNameText"></span>` 与 `#detailCopyNameBtn`（`btn btn-text btn-small`，`data-i18n="detail.copyName"`）；SHA `<dd id="detailSha256" class="detail-sha256">` 改为内含 `<span id="detailSha256Text"></span>` 与 `#detailCopyShaBtn`（`data-i18n="detail.copySha"`）。
     - el 缓存：`detailOutputName` 保留为 dd（用于可能的样式），新增 `detailOutputNameText/detailCopyNameBtn/detailSha256Text/detailCopyShaBtn`；`detailSha256` 由 dd 改为指向 span（更新缓存 id 映射）。
     - `populateResultDetail()`：输出名与 SHA 改为写入对应 span（`item.name` / `item.sha256 || tr('detail.none')`），不再对含按钮的 dd 整体 textContent（避免清空按钮）。
     - `copyDetailField(kind)`：取 `state.detailResult`；`sha` 复制 `item.sha256`，`name` 复制 `item.name`；空值（SHA 缺失）给 `detail.copyEmpty` 警告；否则 `await copyTextToClipboard(text)`，成功 `setStatus('detail.copiedSha'/'detail.copiedName')`，失败 `status.errorCopyFailed`。
     - bindEvents 绑定两按钮；按钮位于详情弹窗内，复用既有焦点陷阱与 Esc 关闭。
   - 验证：生成 1 个成功 PDF→打开详情→点复制 SHA，授权剪贴板后 `navigator.clipboard.readText()` 等于详情 SHA；点复制输出名等于 `item.name`；无 SHA 的失败项点复制给友好提示且无 pageerror；zh/en 文案完整。

3. **N 配置导入预览确认 + 字段级校验**（导入健壮性/体验，87 分）
   - 现状核实：`importConfigFile(file)`（L7059）FileReader 解析后**立即** `applyConfig(data)`（L7021，严格校验 `app/schema`，失败仅通用 `config.errorInvalid`）；`applyConfig` 内部复用 `normalizeWmSettings`（L6185，要求 `raw.settings` 且 text/color 合法）、`normalizeNameSettings`（L6521，要求 pdf/zip 模板非空）。导入前无预览、无字段级提示。
   - 实现（不改 `applyConfig` 应用逻辑，仅在其前加预览闸门）：
     - HTML：新增 `#configPreviewModal.modal-overlay`（复用 `modal-overlay/modal-dialog`、`role=dialog aria-modal`），头部 `#configPreviewTitle` + 关闭 `#configPreviewClose`，主体 `<ul id="configPreviewBody" class="config-preview-list">`，底部 `#configPreviewCancel`（次要）与 `#configPreviewConfirm`（主要，`data-i18n="config.previewConfirm"`）。
     - el 缓存新增 `configPreviewModal/configPreviewTitle/configPreviewBody/configPreviewClose/configPreviewCancel/configPreviewConfirm`。
     - `importConfigFile(file)`：读文本→`JSON.parse`（失败维持 `config.errorInvalid`）→`openConfigPreview(data)`；不再直接 apply。
     - `buildConfigPreview(data)`：返回 `{ valid, schemaOk, rows:[{label,value,ok}], warnings:[], errors:[] }`：
       - `app==='image-pdf-watermark-tool'` 且 `schema===CONFIG_SCHEMA`：schemaOk；否则 error（不允许确认）。
       - 语言：`data.language` 为 zh/en 显示，否则 warning（将保持当前语言）。
       - DPI：`['150','200','300'].indexOf(String(data.dpi))>=0` 显示值，否则 warning（将忽略）。
       - 水印：`data.watermark` 存在时用 `normalizeWmSettings(data.watermark)` 试规范化；成功显示水印文字/角度/透明度/布局，失败给 error（该段将被忽略）；缺失给 info 行。
       - 命名：`data.naming` 存在时用 `normalizeNameSettings(data.naming)` 试规范化；成功显示 PDF/ZIP 模板与冲突策略，失败给 error；缺失 info。
       - 自定义水印预设：`Array.isArray(data.customWatermarkPresets)` 时显示数量（`applyConfig` 会合并去重、上限 20）。
     - `openConfigPreview(data)`：`state.pendingConfig=data`；渲染 body（每行状态点 + 标签 + 值/说明，复用 `--verified/--caution/--seal`）；`valid` 时确认按钮可用，否则禁用并仅允许关闭；显示弹窗、焦点到确认/关闭。
     - `confirmConfigImport()`：隐藏弹窗；若 `state.pendingConfig` 则 `applyConfig(state.pendingConfig)`；清空 pending。`cancelConfigImport()`：隐藏、清空 pending（不应用）。
     - bindEvents：确认/取消/关闭/遮罩点击；`initModalFocusTrap(el.configPreviewModal)`；全局 Esc 处理器在 `envCheckModal` 分支前新增 `configPreviewModal` 关闭分支。
   - 安全：纯本地 JSON 数据，不执行其中任何代码；预览不写任何偏好，确认后才走既有 `applyConfig`；不读取用户文件内容。
   - 验证：导出一份合法配置→导入→弹窗显示语言/DPI/水印/命名/预设摘要，点确认后 `#wmText` 等被应用、状态成功；构造缺字段/坏 schema JSON→弹窗显示错误且确认禁用、不改变当前设置；点取消/关闭/遮罩/Esc 均不应用；损坏 JSON 仍走 `config.errorInvalid`；无外部请求、无 pageerror。

4. **X 队列批量清理“已成功生成”的输入文件（仅清队列，不删磁盘/结果）**（批量收尾效率，82 分）
   - 现状核实：队列工具栏（L1314-1328）仅有全选/搜索/排序/`#clearBtn`（`clearFiles` L7882 会同时清空 results/zip/历史之外的全部状态，过重）；单行 `removeFileById`（L7856）与文件列表点击委托（L10074）可删单项；无“按成功结果批量移除已处理输入”的动作。结果项含 `sourceName`（生成时 `item.name`，见 generate L9405/9411）与 `sourceId`。
   - 实现：
     - HTML：`.file-tools` 内 `#clearBtn` 前新增 `#cleanDoneFilesBtn`（`btn btn-text btn-small`，`data-i18n="file.cleanDone"`，`title=data-i18n-title="file.cleanDoneTitle"`）。
     - el 缓存新增 `cleanDoneFilesBtn`。
     - `getSucceededSourceNameSet()`：遍历 `state.results`，取 `item.ok && !item.skipped && item.sourceName`，加入 `Set`（精确相对路径）；同时建 basename 兜底集合（`split('/').pop()`）。
     - `cleanSucceededQueueFiles()`：`if (state.running) return;`；计算 `state.files` 中 `name` 命中精确集合或 basename 兜底集合的项；为 0 时 `setStatus('file.cleanDoneNone',null,'warn')` 返回；`window.confirm(tr('file.cleanDoneConfirm',{n:matched.length}))` 取消则返回；逐项复用 `removeFileById` 的 blob URL 释放与 `delete state.selectedFiles[id]` 逻辑（抽成内部 `removeQueueFile(item)` 或在循环内联，避免重复），splice 后 `renderFileList()/renderQueueHealth()/updateNamePreview()/schedulePreview()/updateRunState()/updateSteps()`，`setStatus('file.cleanDoneDone',{n})`。
     - 红线：**只移除队列中的输入条目，绝不删除磁盘文件，绝不清空 `state.results`/ZIP/历史**；失败/跳过项保留在队列便于重试。
     - bindEvents 绑定点击；运行中按钮禁用（在 `updateRunState` 既有禁用逻辑处一并处理，若该函数集中管理按钮 disabled，则加入；否则点击函数内守卫即可）。
   - 验证：生成 2 个成功 PDF + 1 个确定性失败（越界页范围）→点“清理已完成”，accept confirm 后队列只剩失败项（`#fileList .file-item` 计数=1），结果列表仍为 3 条（成功结果未被删）；无成功项时点击给 warn 且不弹 confirm；取消 confirm 队列不变；运行中点击无效；无 pageerror。

5. **J 水印预览当前页导出 PNG**（创意/体验效率，82 分）
   - 现状核实：预览区 `#previewStage`（L1607）+ `#previewControls`（L1609-1619）；`renderPreviewPage()`（L8523）把加水印后的 canvas 追加到 stage，`el.previewStage.querySelector('canvas')` 即用户所见当前页；`state.previewScale` 仅改 CSS 显示尺寸，canvas 内部分辨率为原始栅格化尺寸。无预览图导出。
   - 实现：
     - HTML：`#previewZoomResetBtn` 后新增 `#previewExportPngBtn`（`btn btn-secondary btn-small`，`data-i18n="preview.exportPng"`）。
     - el 缓存新增 `previewExportPngBtn`。
     - `exportPreviewPng()`：取 `el.previewStage.querySelector('canvas')`；无 canvas 时 `setStatus('preview.exportEmpty',null,'warn')`；`canvas.toDataURL('image/png')`（内容全本地矢量/文字，无跨域污染，try/catch 兜底）；用临时 `<a download="watermark-preview_<stamp>.png" href=dataUrl>` 触发下载（复用 `stamp()`）；成功 `setStatus('preview.exported')`，异常 `setStatus('preview.exportFail',null,'error')`。
     - bindEvents 绑定；按钮位于 `#previewControls` 内，仅在有预览时随控件显示。
   - 验证：导入 1 个 PNG/PDF 等待预览 canvas 出现→点导出，Playwright 监听 download，文件名 `.png`、dataURL 可解码为 PNG（魔数 `\x89PNG`）；无预览时按钮不可见/点击给 warn；zh/en 文案完整；无外部请求。

### 1.2 配套测试债（不占 5 方案名额，轻量评估）

- **M 协作式取消确定性 pending 慢夹具 E2E（v1.22–v1.26 连续顺延）**：本轮继续以 smoke 取消段（慢夹具 + 协作式停止）为证据；独立 pending 夹具存在悬挂/稳定性风险，不强行引入，如实顺延 v1.28，不伪造通过。

### 1.3 不做（Out of Scope，避免扩散）

- 不做 R 生成完成自动滚动/焦点管理（79 分，与 J 同分但 headless 可测性弱、增量小，顺延）；不做 L 统一 safeStorage 封装（70，触碰启动回填与 ~20 处 localStorage 调用，回归面中，顺延）；不做 A 导入阶段 PDF 页数预检（70，触碰 `addFiles` 异步解析，卡顿风险，顺延）；不做 T 本地图片 Logo 水印（67，触碰水印绘制核心与持久化，范围偏大，顺延）；不做 D 纸张安全区（68）/V 多层水印（68，触碰绘制核心，版式回归高风险）；不做 F ZIP 打包进度（64，刻意同步打包，改异步有下载时序风险）。
- 不改变 AES-256/权限位/随机 owner 密码底层（v1.16/v1.19/v1.20 回归兜底）；不新增任何密码持久化；P 历史 CSV 与 Q 复制均不含密码。
- 不修改 `upgrade-versions/` 下任何历史版本目录；全量回归脚本仅在 `/tmp/v127-regression/` 副本适配版本号与输出目录。
- 不创建/修改定时任务、不 git push、不生产/公开发布、不删除用户原始文件、不支付、不改凭据、不对外发送。

## 2. 候选发散与统一评分（12 项，权重合计 100）

评分维度与权重：用户价值 25、可行性 20、低回归风险 15（风险越低分越高）、低维护成本 10、可测试性 10、安全合规 10、易回滚 5、工作量收益 5（风险/成本/难度类按越低越好计分）。

| # | 候选 | 类型 | 用户25 | 可行20 | 低风险15 | 低维护10 | 可测试10 | 安全10 | 易回滚5 | 工作量5 | 总分 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P | 运行历史单条删除 + 历史 CSV 导出 | 数据管理/健壮 | 18 | 19 | 14 | 9 | 10 | 10 | 5 | 5 | **90** | 入选 |
| Q | 结果详情一键复制 SHA-256/输出文件名 | 效率 | 16 | 19 | 15 | 9 | 9 | 10 | 5 | 5 | **88** | 入选 |
| N | 配置导入预览确认 + 字段级校验 | 健壮/体验 | 20 | 18 | 13 | 8 | 9 | 10 | 5 | 4 | **87** | 入选 |
| X | 队列批量清理已成功源文件（仅队列） | 批量效率 | 18 | 16 | 12 | 8 | 9 | 10 | 5 | 4 | **82** | 入选 |
| J | 水印预览当前页导出 PNG | 创意/体验效率 | 16 | 17 | 13 | 8 | 9 | 10 | 5 | 4 | **82** | 入选 |
| R | 生成完成自动定位结果区 + 焦点管理 | 体验/无障碍 | 14 | 16 | 14 | 9 | 7 | 10 | 5 | 4 | 79 | 落选：与 J 同分，headless 可测性弱、增量小，顺延 |
| M | 协作式取消确定性 pending 慢夹具 E2E（测试债） | 可测试性 | 8 | 13 | 14 | 9 | 10 | 10 | 5 | 3 | 72 | 落选：smoke 取消段已覆盖，顺延 v1.28 |
| L | 统一 safeStorage 封装 + 存储不可用提示 | 健壮/可维护 | 14 | 14 | 10 | 7 | 8 | 10 | 4 | 3 | 70 | 落选：触碰启动与多处存储调用，顺延 |
| A | 导入阶段 PDF 页数/渲染负载预检 + 移动 DPI 建议 | 健壮/移动 | 16 | 13 | 9 | 7 | 8 | 10 | 4 | 3 | 70 | 落选：触碰 addFiles 异步解析，卡顿风险 |
| D | 统一纸张 A4/Letter 与水印坐标百分比安全区 | 实用/版式 | 16 | 13 | 9 | 7 | 7 | 10 | 4 | 2 | 68 | 落选：触碰栅格化/绘制核心，版式回归高风险 |
| T | 水印支持本地图片 Logo/印章（内联 dataURL） | 创意/实用 | 19 | 12 | 8 | 6 | 7 | 9 | 4 | 2 | 67 | 落选：触碰绘制核心与持久化，范围偏大 |
| F | ZIP 打包进度/防重复点击反馈 | 体验/健壮 | 13 | 12 | 9 | 7 | 7 | 10 | 4 | 2 | 64 | 落选：刻意同步打包，改异步有下载时序风险 |

> 剔除（不列为候选，避免凑数）：水印预设/角度/布局/平铺/占位符多行（v1.6/v1.22/v1.23）、失败单项/聚合诊断复制（v1.9/v1.24/v1.25）、失败自动重试主流程与手动重试一致性（v1.15/v1.26 C）、完成通知/ETA/暂停/拖拽/勾选 ZIP/快捷键/历史统计/指纹/扁平化（均已具备）、结果 CSV 与扩展字段（v1.8/v1.13/v1.17，本轮 P 为历史数据域）、配置 JSON 导入导出（v1.8，本轮 N 为导入预览闸门）、运行历史 JSON 导出/导入（v1.26 B，本轮 P 为单条删除+CSV）、剪贴板粘贴图片（v1.8）、结果成功/失败筛选与排序（v1.10/v1.23）、aria-live 进度播报（已有多处 polite/status）、网页直选 NAS 目录（需后端，超单文件约束）、ZIP 加密（既有安全边界）、预览缩放/翻页（v1.13，本轮 J 为导出）。

入选组合说明：P 属“跨批次数据管理”，Q 属“结果详情效率”，N 属“配置导入健壮性”，X 属“批量队列收尾”，J 属“预览创意导出”；全部为纯前端/静态检查、单文件离线、可 file:// E2E 验证，不触碰 AES-256/权限位/随机 owner 底层，不引入服务端/构建/外部依赖。

## 3. 精确改动设计（实施时以唯一字符串断言补丁，禁止裸替换）

> 行号以当前 v1.26 文件（`\n` 分隔，共 10786 行）为准，仅作参考；补丁脚本 `evidence/apply-v127.py` 每组 old 命中数断言，任一不符即整体不写回（事务保护）。

- P01 版本号：主文件内 `v1.26.0` 共 13 处（`#appVersion` L1270、CSS 注释 L1197/1216/1237、元数据/兜底版本字符串 L6781/8773/8842/8938/8966、注释 L10503 等）全部替换为 `v1.27.0`（期望命中 13，实施时以 `count` 复核）；`v1.26.0` 残留 0；`v1.23.0` 仅保留 1 处 CSS 历史注释、`v1.20.0` 保留 2 处历史注释（不强制改）。
- P02 P 历史：history-head 加 `#exportHistoryCsvBtn`；el 缓存加 1 项；新增 `deleteHistoryRecord/exportRunHistoryCsv`；`renderRunHistory` 行内加删除按钮；`el.historyList` 事件委托；bindEvents 绑定 CSV 按钮。
- P03 Q 详情复制：详情弹窗输出名/SHA 改为 span+复制按钮；el 缓存调整；`populateResultDetail` 写 span；新增 `copyDetailField`；bindEvents 绑定。
- P04 N 配置预览：新增 `#configPreviewModal` 静态 DOM；el 缓存加 6 项；`importConfigFile` 改为解析后 `openConfigPreview`；新增 `buildConfigPreview/openConfigPreview/confirmConfigImport/cancelConfigImport` 与 `state.pendingConfig`；bindEvents 绑定 + 焦点陷阱 + Esc 分支。
- P05 X 队列清理：file-tools 加 `#cleanDoneFilesBtn`；el 缓存加 1 项；新增 `getSucceededSourceNameSet/cleanSucceededQueueFiles`（复用 blob 释放）；bindEvents 绑定。
- P06 J 预览导出：preview-controls 加 `#previewExportPngBtn`；el 缓存加 1 项；新增 `exportPreviewPng`；bindEvents 绑定。
- P07 CSS：新增 `.history-delete-btn`、`.detail-copy-btn`、`.config-preview-list/.config-preview-item/.config-preview-dot` 等少量样式，全部使用既有 CSS 变量（`--sheet/--rule/--ink/--ink-soft/--seal/--caution/--verified/--paper`），深色模式自动适配，不引入外部字体/图片。
- P08 i18n：zh/en 同步新增 `history.exportCsv/delete/deleteAria/deleteConfirm/deleted/csvEmpty`、`detail.copySha/copyName/copiedSha/copiedName/copyEmpty`、`config.previewTitle/intro/confirm/cancel/section* /invalid/warn/ok`、`file.cleanDone/cleanDoneTitle/cleanDoneConfirm/cleanDoneNone/cleanDoneDone`、`preview.exportPng/exported/exportFail/exportEmpty` 等键，键集合一致（Y 门禁）；所有新增可见文案走 `tr()`/`data-i18n`。
- P09 静态检查：复制 v1.26 `static-check.py` 为 v1.27 版，更新版本号断言（v1.27.0≥8、残留 v1.26.0=0）、符号清单加入 P/Q/N/X/J 关键符号与新 id、保留 14 块 `node --check`、零外链、i18n zh/en 键一致与引用完整性门禁；结构断言加 `configPreviewModal/exportHistoryCsvBtn/detailCopyShaBtn/cleanDoneFilesBtn/previewExportPngBtn`。
- P10 专项 E2E `e2e-v127-history-config-detail-queue-preview.py`（Playwright + Chromium）：覆盖 P/Q/N/X/J 五组（见 §4.1）。
- P11 全量回归：复制 v1.26 regression 7 脚本 + v1.26 专项到 `/tmp/v127-regression/`，仅适配版本断言 `v1.27.0` 与 OUT 隔离，不改历史归档。
- P12 归档：record 后写全角 README 双写、更新 INDEX/CHANGELOG/根 README/run-log/schedule-plan、重建 code-snapshot、F 盘备份并哈希校验、present_files 交付。

## 4. 验收标准

### 4.1 专项 E2E（Playwright + Chromium，file:// 为主）

1. **V 版本/离线**：`#appVersion==='v1.27.0'`；零真实外部 http(s) 请求；无意外 pageerror。
2. **P 历史删除/CSV**：预置 2 条历史刷新→面板 2 行；删除首条（accept confirm）→1 行且 localStorage 持久化；取消 confirm 不删除；导出 CSV download 含表头与记录、无 password；空历史导出给 warn。
3. **Q 详情复制**：生成 1 个成功 PDF→详情 SHA 与输出名复制按钮存在；授权剪贴板后复制 SHA 读回一致、复制输出名一致；无 SHA 项点击给友好提示；无 pageerror。
4. **N 配置导入预览**：合法配置导入→`#configPreviewModal` 显示摘要且确认可用；确认后应用（`#wmText` 变化/状态成功）；坏 schema/缺字段→错误态、确认禁用、当前设置不变；取消/关闭/遮罩/Esc 不应用；损坏 JSON 走原错误提示。
5. **X 队列清理**：2 成功 + 1 失败夹具→清理后队列仅剩失败项、结果列表仍 3 条；无成功项 warn 且不弹 confirm；取消不变；运行中守卫。
6. **J 预览导出**：导入图片/PDF 出现预览 canvas→点导出监听 download，文件名 `.png` 且魔数正确；无预览时按钮不可用/点击 warn。
7. **Y 双语**：en 下新增按钮文案非 key 原文；zh 下中文文案正确；zh/en 键集合一致由静态门禁保证。

### 4.2 全量回归（/tmp 副本适配，不改 upgrade-versions 历史归档）

- 静态：全部内联 `<script>` 块 `node --check` 通过；零外部 http(s) script/link；HTMLParser 静态检查；版本号 v1.27.0≥8、残留 v1.26.0=0。
- smoke（v1.21 脚本副本，版本断言改 v1.27.0，取消段沿用）、edge 4/4、v1.16 主回归 34/34、v1.19 38/38、v1.20 41/41、v1.24 32/32、v1.25 31/31、v1.26 专项 39/39；加密夹具 `/tmp/pdf-encrypt-check/sample-text.pdf` 若跨天丢失用 reportlab 重建（仅测试夹具，非产品改动）。
- 重点：P 改动历史渲染/事件委托不影响 v1.26 历史导入导出；Q 重构详情 dd 结构后导航（W）与随机密码复制不回归；N 在导入前加闸门不影响配置导出与既有 applyConfig；X 仅清队列不影响生成/结果/ZIP；J 纯新增预览导出。

### 4.3 安全与隐私红线

- 单文件 HTML、原生 JS、CSS/JS/图标内联、file:// 双击可用、文件不上传、默认零外部网络依赖。
- P 仅导出/删除本机运行摘要（无密码/文件内容/Cookie）；Q 复制的是当次结果 SHA/文件名（非密码）；N 预览为本地 JSON、不执行代码、确认前不写偏好；X 只移除队列条目、不删磁盘文件、不清结果；J 导出本地 canvas 为 PNG、不联网。
- 不创建/修改定时任务、不 git push、不生产/公开发布、不删除用户原始文件、不支付、不改凭据、不对外发送；日志/报告/README/run-log 不含密码/Cookie/token。

## 5. 回滚与归档

- 回滚：用 `pdf-watermark-tool_v1.26.0.html`（SHA `640264ab…`）覆盖 `pdf-watermark-tool.html` 即可回到 v1.26.0；本版新增偏好键（若有）均为纯偏好，旧版本忽略，无数据库/服务端迁移；P 删除的历史仅作用于既有 `wb-image-pdf-run-history-v1` 键（删除前可由 v1.26 JSON 导出备份），N 预览不产生新持久化键。
- 归档：`upgrade-versions/versions/v1.27.0/`（upgrade-plan.md、implementation-notes.md、verification-report.md、manifest.json、全角 `readme-（v1.27.0）.md`、专项 E2E 脚本与输出、static-check 脚本与输出、evidence/apply-v127.py、regression/、code-snapshot.tar.gz）；根目录双写 `pdf-watermark-tool_v1.27.0.html` 与 `readme-（v1.27.0）.md`；更新 INDEX.md、CHANGELOG.md、根 README.md、run-log.json、schedule-plan.json；F 盘 `F:\我的小程序\pdf-watermark-tool` 备份并哈希校验。
