# v1.13.0 实施记录

- 版本：v1.13.0
- 触发性质：第 5 次定时触发（计划 7 次）
- 触发时间：2026-12-03 23:06:54（Asia/Shanghai）
- 基线：v1.12.0
- 基线工作主文件 SHA-256：`72220a8dd0786266cb58a4ac7be21bfd7300647ad727a5d39518cdfca0d26328`
- 最终工作主文件：`pdf-watermark-tool.html`
- 最终版本化文件：`pdf-watermark-tool_v1.13.0.html`
- 最终 HTML 大小：3,277,389 bytes
- 最终 HTML SHA-256：`1063c7fca9b40b745d720a18d22888df8c977b198f009cf2b755067014af1d1d`

## 1. 候选与取舍

本次先形成 11 个互不重复候选，覆盖实用功能、体验/创意效率、健壮性/可测试性/可维护性。评分权重为用户价值 25、可行性 20、回归风险 15、维护成本 10、可测试性 10、安全合规 10、回滚难度 5、工作量收益 5；风险、成本和难度按越低越好计分。

最终入选前五：

1. 逐文件输出命名预览与冲突预检（95 分）。
2. 弹窗统一焦点陷阱与 aria-live 增强（90 分）。
3. 结果 CSV 字段增强（90 分）。
4. Blob URL 生命周期清理（85 分）。
5. 水印预览多页选择与缩放（84 分）。

顺延候选：队列拖拽排序、失败自动重试与指数退避、重复文件内容指纹检测、本地运行历史统计仪表盘、PDF 页码范围选择、ZIP 扁平化目录选项。顺延原因和评分详见 `upgrade-plan.md`。

## 2. 实际改动

### 2.1 逐文件输出命名预览与冲突预检

- 在输出区命名示例下方新增 `#namePreviewToggleBtn`、`#namePreviewPanel`、`#namePreviewZip`、`#namePreviewSummary` 和 `#namePreviewList`。
- 新增 `toggleNamePreview()` 与 `renderNamePreviewTable()`。
- 预览复用现有 `buildOutputRelativePath()`、`renderZipName()` 和 `claimOutputName()`，不执行真实转换、不创建文件。
- 按当前冲突策略显示：
  - `rename`：重复项显示自动编号后的预计输出名；
  - `skip`：重复项标记为“将跳过”；
  - `overwrite`：后出现的重复项标记为“将覆盖”。
- 文件增删、手动排序、命名模板变化、冲突策略变化、语言切换和面板展开时刷新。
- 面板默认收起，展开状态仅保存在当前页面会话，不写入持久化配置。

### 2.2 弹窗焦点陷阱与可达性增强

- 新增通用 `getFocusableElements()`、`handleModalTabKeydown()`、`initModalFocusTrap()` 和 `restoreTriggerFocus()`。
- 为结果详情弹窗、应用内 PDF 查看器和图片查看器初始化 Tab/Shift+Tab 焦点圈定。
- 结果详情、PDF 查看器和图片查看器关闭后把焦点归还给触发按钮；PDF/图片查看器打开时记录触发元素。
- 为 `#pdfViewer`、`#imgViewer` 补充 `role="dialog"`、`aria-modal="true"` 和标题关联。
- `#statusText` 补充 `role="status"` 与 `aria-live="polite"`；`#globalError` 补充 `role="alert"`。
- 未改变既有 Esc 关闭、遮罩点击关闭、快捷键弹窗和方向键翻页行为。

### 2.3 结果 CSV 字段增强

- `buildResultCsv()` 保留原有 7 列，在末尾追加：
  - `源文件大小字节`
  - `输出页数或图片数`
  - `生成时间`
- 成功结果在 `processFileItem()` 中记录 `sourceSize` 与 `createdAt`；失败和跳过结果也记录源大小与生成时间，输出页数按 0 或空值处理。
- CSV 仍由本地 `TextEncoder` 和 Blob 生成，不发起网络请求。

### 2.4 Blob URL 生命周期清理

- 新增 `safeRevokeObjectURL()`、`revokeResultBlobUrls()` 和 `revokeZipBlob()`。
- 新一轮生成开始前释放上一轮结果 PDF、全部 ZIP 和选中 ZIP 的 Blob URL。
- 清空文件时释放结果、ZIP 和选中 ZIP URL，并关闭图片查看器、清理多页预览状态。
- `buildZipLink()` 与 `buildSelectedZipLink()` 重建前释放旧 ZIP URL；`state.selectedZip` 用于保存当前选中 ZIP 的 URL 和元数据。
- 当前仍被下载链接引用的 URL 不在重建前提前释放；重试流程保留仍有效的成功结果 URL，失败结果本身没有 PDF Blob URL。

### 2.5 水印预览多页选择与缩放

- 预览区新增 `#previewControls`、页码下拉框、上一页/下一页、缩放控件和复位按钮。
- `doPreview()` 成功转换后缓存 `state.previewCanvases`，默认显示第 1 页；切换页码时通过 `renderPreviewPage()` 对对应原始画布重新应用当前水印参数。
- 缩放范围为 50%–300%，支持复位；缩放状态通过 canvas 宽度和预览舞台滚动区域呈现。
- 使用 `previewRenderToken` 防止快速切换页码或缩放时旧异步渲染覆盖新页面。
- 切换文件、参数变化重新预览、清空文件或预览失败时清理旧页码和缩放状态。
- 预览完全在本地完成，不改变正式生成引擎的输出格式。

### 2.6 界面、i18n 与文档

- 页面版本标识更新为 `v1.13.0`。
- 中英文词典新增命名预览、预览页码、缩放和页码说明文案。
- 更新根目录 `README.md` 的功能列表、版本表、当前产物大小/SHA-256 和主线版本说明。
- 更新 `upgrade-versions/CHANGELOG.md`，在顶部新增 v1.13.0 条目。
- 新增版本专属全角括号 README：`readme-（v1.13.0）.md`，同时保存到项目根目录和版本目录。

## 3. 关键技术决策

1. **命名预检不另写一套路径规则**：直接复用正式生成使用的 `buildOutputRelativePath()` 和 `claimOutputName()`，避免预览与真实输出不一致。
2. **焦点陷阱采用通用事件委托**：三个弹层结构不同，但 Tab 循环逻辑一致；只在弹层根节点绑定一次 keydown，避免重复监听。
3. **CSV 只追加列不删除旧列**：保持旧表格和下游脚本兼容；新增字段对失败/跳过行使用安全默认值。
4. **Blob 清理只释放明确不再使用的 URL**：重建 ZIP 或新一轮生成时释放旧 URL；正在被当前下载按钮引用的 URL 由重建流程替换后释放，避免误释放。
5. **多页预览缓存原始画布而不是缓存水印结果**：切换水印参数时可重新应用，避免把旧水印像素当作新参数结果。
6. **单文件离线约束不变**：未引入 CDN、服务端、账号、付费 API、构建步骤或外部图片资源；浏览器测试外部请求数为 0。

## 4. 测试与验证

- 13 个内联 script 块全部通过 `node --check`。
- 静态扫描 `src/href` 外部引用 0 个、CSS `url()` 外部引用 0 个。
- v1.13.0 专项 Playwright 冒烟：`SMOKE_TEST_PASSED`。
- v1.12.0 回归 Playwright 冒烟：`SMOKE_TEST_PASSED`。
- 专项测试覆盖：版本标识、新增控件、中英文切换、命名预览三种冲突状态、多页 PDF 预览与缩放、CSV 新列、结果详情/PDF/图片查看器焦点陷阱、清空时 Blob URL 释放、移动端 390px 无横向溢出、pageerror 和外部请求检查。
- 真实输出分别保存在 `smoke-output.txt`、`regression-output.txt` 和 `static-check-output.txt`。

## 5. 偏差与遗留问题

- 无入选方案在实施中被替换；五个方案均已实现并通过浏览器冒烟。
- 队列拖拽排序、自动重试、内容哈希去重、运行历史仪表盘、PDF 页码范围和 ZIP 扁平化仍顺延到后续版本。
- 多页预览当前缓存本次转换得到的画布；超大 PDF 的预览内存占用仍受浏览器和 PDF.js 渲染限制，正式批量生成仍按既有逐文件流程执行。
- 本地 Windows F 盘备份已执行成功：`MYREMOTEPC` 的 `F:\我的小程序\pdf-watermark-tool` 已保存 HTML、README 和报告；HTML 与首次 README 的 SHA-256 校验一致。补充备份说明后的最终文档将以 `_retry` 后缀另存，详细状态以 `verification-report.md` 和 `run-log.json` 的 `local_backup` 记录为准。
- 本次不是第 7 次触发，不生成“一周升级总结.md”。

## 6. 回滚方式

1. 使用根目录 `pdf-watermark-tool_v1.12.0.html` 覆盖工作主文件 `pdf-watermark-tool.html`。
2. 或从 `upgrade-versions/versions/v1.12.0/code-snapshot.tar.gz` 恢复 v1.12.0 归档。
3. 本地 Windows `F:\我的小程序\pdf-watermark-tool` 保留 v1.12.0 备份，可直接打开。
4. v1.13.0 版本目录、版本化 HTML、README 和快照保留为审计记录，不删除。
