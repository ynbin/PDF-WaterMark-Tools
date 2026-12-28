# v1.10.0 同版本代码精简报告

- 执行时间：2026-12-01 22:45:50（Asia/Shanghai）
- 版本号：保持 `v1.10.0`，未新建语义化版本
- 优化对象：`pdf-watermark-tool.html` 与根目录版本化副本 `pdf-watermark-tool_v1.10.0.html`
- 优化前 SHA-256：`02a2885d9e7e660eaba04d460d07032830c4acd83e947d4f3918275ba6b0e0f8`
- 优化后 SHA-256：`18b48b8c270b24d24af312b2c523596c43a0cf229d832dc8e7aee3977a0421e2`
- 文件大小：3,846,857 bytes → 3,204,271 bytes，减少 642,586 bytes（16.70%）

## 1. 用户要求

在不改变 v1.10.0 版本号、不减少既有功能的前提下，清理代码中的垃圾代码和冗余，降低单文件体积。

## 2. 清理范围

### 2.1 移除未被调用的 JSZip 内联库

- 移除内联 JSZip UMD 脚本块：641,867 个字符。
- 全文件静态检查确认：除 JSZip 库自身定义外，业务代码没有 `JSZip` 全局调用。
- 当前批量 ZIP 打包由自研 `window.MiniZip` 承担，业务代码调用 `window.MiniZip.build(...)`。
- 保留 `MiniZip`、`OfflineDL`、`Converter`、`Watermark`、`I18n` 等全部业务模块。

### 2.2 移除确认无引用的业务函数

- 移除 `outputName(name)`：该旧辅助函数已被 `renderNameTemplate(...)` 与 `buildOutputRelativePath(...)` 取代，全文件无调用。
- 移除 `formatStamp(d)`：该旧函数已被 `stampParts(d)` 与 `renderNameTemplate(...)` 取代，全文件无调用。

### 2.3 移除重复 i18n 键

- 中文和英文词典中各有两条 `status.wmPresetApplied`。
- JavaScript 对象后定义的键覆盖前定义的键；本次移除每语言中先定义、运行时不会生效的重复项，保留后定义的有效文案。
- 运行时文案与优化前一致。

## 3. 明确保留的能力与依赖

以下模块均仍被业务代码使用，未删除：

- `pdfjsLib` / `pdfjsWorker`：PDF 读取与页面渲染。
- `PDFLib`：图片型 PDF 生成。
- `XLSX` / SheetJS：xlsx、xls、csv 表格读取与 HTML 转换。
- `html2canvas`：docx、xlsx、xls、csv 转 canvas 的离屏渲染。
- `MiniZip`：离线 ZIP 打包。
- `Watermark`：斜向平铺水印。
- `Converter`：文件转换与 PDF 输出。
- `OfflineDL`：离线下载、预览和分享兜底。
- `I18n`：中英文切换。
- 既有 PDF、图片、文件夹、ZIP、CSV、配置导入导出、预设、筛选、搜索、快捷键、移动端、批量取消、预检和错误诊断功能均保留。

本次未对第三方库做激进压缩或删除许可证注释，避免破坏离线单文件兼容性和许可证合规。

## 4. 验证记录

### 4.1 静态检查

- `HTMLParser` 解析优化后的 HTML：通过。
- 提取全部 13 个内联脚本块并执行 `node --check`：全部 `PASS`。
- 优化后脚本块数量：13（优化前 14，减少的是未使用的 JSZip 块）。

### 4.2 Playwright 浏览器冒烟

测试脚本：`optimization-smoke_test.py`

命令：

```bash
python3 upgrade-versions/versions/v1.10.0/optimization-2026-12-01/optimization-smoke_test.py
```

结果：`SMOKE_TEST_PASSED`

覆盖内容包括：

- 页面加载与 `#appVersion == v1.10.0`。
- 中英文切换和快捷键帮助。
- 导入预检、重复文件、空文件、不支持格式和系统文件提示。
- PNG 批量转换、水印 PDF 生成、失败项与成功项结果。
- 结果筛选、关键词搜索和筛选状态持久化。
- 390×844 移动端布局与弹窗可用性。
- 协作式批量停止并保留已完成结果。
- 关键全局 API 存在，且 `window.JSZip === undefined`。

### 4.3 定向离线与 ZIP/水印检查

命令通过 Playwright + Chromium `file://` 执行，结果：

- `pdfjsLib`、`PDFLib`、`XLSX`、`html2canvas`、`MiniZip`、`Watermark`、`Converter`、`OfflineDL`、`I18n` 均存在。
- `MiniZip.build(...)` 生成合法 ZIP 字节，文件头为 `PK`。
- `Watermark.apply(...)` 可生成同尺寸水印 canvas。
- 页面加载期间外部 `http://` / `https://` 请求数为 0。
- 无 `pageerror`。
- 页面版本标识仍为 `v1.10.0`。

## 5. 备份与回滚

优化前完整文件已备份至：

`optimization-backups/pdf-watermark-tool_v1.10.0_before-cleanup.html`

该备份 SHA-256 与优化前工作主文件一致：

`02a2885d9e7e660eaba04d460d07032830c4acd83e947d4f3918275ba6b0e0f8`

回滚方式：

1. 用 `optimization-backups/pdf-watermark-tool_v1.10.0_before-cleanup.html` 覆盖 `pdf-watermark-tool.html`。
2. 同步覆盖 `pdf-watermark-tool_v1.10.0.html`。
3. 或从 `upgrade-versions/versions/v1.10.0/code-snapshot.tar.gz` 恢复优化前 v1.10.0 快照。

## 6. 备注

- 本次是同一版本内的代码精简，不改变版本号，也不新建 v1.10.1。
- `upgrade-versions/versions/v1.10.0/` 内原始方案、验证报告、manifest 和 `code-snapshot.tar.gz` 作为历史审计记录保留，未改写。
- 根目录 `pdf-watermark-tool_v1.10.0.html` 与工作主文件 `pdf-watermark-tool.html` 内容一致，均为优化后的版本。
