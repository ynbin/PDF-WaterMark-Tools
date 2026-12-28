# readme-（v1.13.0）

- 版本号：v1.13.0
- 触发日期：2026-12-03（Asia/Shanghai）
- 触发性质：第 5 次定时触发（计划 7 次）
- 版本主题：命名预检、多页预览与健壮性增强包
- 基线版本：v1.12.0
- 最终 HTML：`pdf-watermark-tool_v1.13.0.html`
- HTML 大小：3,277,389 bytes
- HTML SHA-256：`1063c7fca9b40b745d720a18d22888df8c977b198f009cf2b755067014af1d1d`

## 1. 候选创意总数与评分

本次共发散 11 个互不重复候选，覆盖实用功能、体验/创意效率、健壮性/可测试性/可维护性。评分权重：用户价值 25、可行性 20、回归风险 15、维护成本 10、可测试性 10、安全合规 10、回滚难度 5、工作量收益 5；风险、成本和难度类按越低越好计分。

| 排名 | 候选方案 | 总分 | 结论 |
|---:|---|---:|---|
| 1 | 逐文件输出命名预览与冲突预检 | 95 | 入选 |
| 2 | 弹窗统一焦点陷阱与 aria-live 增强 | 90 | 入选 |
| 3 | 结果 CSV 字段增强 | 90 | 入选 |
| 4 | Blob URL 生命周期清理 | 85 | 入选 |
| 5 | 水印预览多页选择与缩放 | 84 | 入选 |
| 6 | 队列拖拽排序 | 84 | 顺延 |
| 7 | 失败自动重试与指数退避 | 77 | 顺延 |
| 8 | 重复文件内容指纹检测 | 76 | 顺延 |
| 9 | 本地运行历史统计仪表盘 | 83 | 顺延 |
| 10 | PDF 页码范围选择 | 74 | 顺延 |
| 11 | ZIP 扁平化目录选项 | 76 | 顺延 |

## 2. 最终入选的 5 个方案及理由

1. **逐文件输出命名预览与冲突预检（95 分）**：直接复用正式生成的命名和冲突规则，生成前即可发现模板错误、批内重名和跳过/覆盖行为，用户价值高、回归风险低。
2. **弹窗统一焦点陷阱与 aria-live 增强（90 分）**：结果详情、PDF 查看器和图片查看器均为高频弹层；统一焦点圈定、焦点归还和状态播报可显著改善键盘与读屏可用性，且不改变主流程。
3. **结果 CSV 字段增强（90 分）**：在不删除旧列的前提下追加源文件大小、输出页数/图片数和生成时间，便于归档审计，改动集中在结果记录和 CSV 序列化。
4. **Blob URL 生命周期清理（85 分）**：多轮生成、清空和 ZIP 重建时释放旧 Blob URL，降低长时间批量操作的内存累积；清理点明确，回滚简单。
5. **水印预览多页选择与缩放（84 分）**：多页 PDF 生成前可切换页面并缩放确认水印效果，减少生成后返工；复用现有本地转换和水印引擎，无需外部依赖。

## 3. 关键功能与改动

- 输出区新增“逐文件命名预览”面板，按当前模板和 `rename/skip/overwrite` 策略显示每个源文件的预计输出路径与状态。
- 预览区新增页码下拉、上一页/下一页、50%–300% 缩放和复位控件；切换页码时本地重新应用当前水印参数。
- 结果 CSV 保留原 7 列，追加“源文件大小字节”“输出页数或图片数”“生成时间”。
- 新一轮生成、清空文件、重建全部 ZIP 或选中 ZIP 时释放不再使用的 Blob URL。
- 结果详情、应用内 PDF 查看器和图片查看器支持 Tab/Shift+Tab 焦点圈定，关闭后焦点归还触发按钮。
- 补充 `role="dialog"`、`aria-modal="true"`、`aria-live="polite"`、`role="alert"` 等语义。
- 中英文文案同步更新；根目录 README 与 CHANGELOG 已更新。

## 4. 验证命令和真实结果摘要

### 静态检查

```bash
node --check /tmp/v113-final-block-*.js
```

结果：13 个内联 script 块全部通过；外部 `src/href` 引用 0 个，外部 CSS `url()` 引用 0 个。

### v1.13.0 专项浏览器冒烟

```bash
python3 upgrade-versions/versions/v1.13.0/smoke_test.py
```

结果：`SMOKE_TEST_PASSED`

覆盖命名预览三种冲突状态、多页 PDF 预览与缩放、CSV 新列、三个弹层焦点陷阱、清空时 Blob URL 释放、移动端无横向溢出、pageerror 和外部请求检查。

### 既有能力回归冒烟

```bash
python3 upgrade-versions/versions/v1.13.0/regression-smoke_test.py
```

结果：`SMOKE_TEST_PASSED`

回归脚本由 v1.12.0 复制并更新版本断言，覆盖既有导入、生成、筛选、快捷键、移动端、取消、预检、ZIP、CSV 和图片查看器流程。

真实输出文件：

- `upgrade-versions/versions/v1.13.0/smoke-output.txt`
- `upgrade-versions/versions/v1.13.0/regression-output.txt`
- `upgrade-versions/versions/v1.13.0/static-check-output.txt`

## 5. 文件路径

- 项目根目录 HTML：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 版本化 HTML：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool_v1.13.0.html`
- 项目根目录 README：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/readme-（v1.13.0）.md`
- 版本目录：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.13.0/`
- 版本目录 README：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.13.0/readme-（v1.13.0）.md`
- 源码快照：`upgrade-versions/versions/v1.13.0/code-snapshot.tar.gz`

## 6. 回滚方式

1. 用根目录 `pdf-watermark-tool_v1.12.0.html` 覆盖工作主文件 `pdf-watermark-tool.html`。
2. 或从 `upgrade-versions/versions/v1.12.0/code-snapshot.tar.gz` 恢复 v1.12.0。
3. 本地 Windows `F:\我的小程序\pdf-watermark-tool` 中保留 v1.12.0 备份，可直接打开。
4. v1.13.0 版本目录、版本化 HTML、README 和快照保留为审计记录，不删除。

## 7. 已知问题与遗留限制

- 队列拖拽排序、失败自动重试、重复文件内容指纹检测、运行历史统计仪表盘、PDF 页码范围选择和 ZIP 扁平化目录选项已评分顺延，未在本版本实施。
- 多页预览缓存本次转换得到的画布；超大 PDF 的预览内存占用仍受浏览器和 PDF.js 渲染限制。
- 网页版不提供 PDF 权限密码；水印仍烧进像素，文字不可选。
- 批内 `overwrite` 只保证本批次/ZIP 内同名条目去重；浏览器下载到磁盘时的重名仍由浏览器下载策略处理。
- 运行历史仅保存在当前浏览器本地，不跨设备同步。

## 8. 离线单文件与文件不上传约束确认

- 本版本仍为单文件 HTML，CSS、JS、图标和第三方库均内联。
- 未引入服务端、账号、付费 API、构建步骤或外部 CDN。
- `file://` 双击可用；浏览器冒烟期间外部 HTTP/HTTPS 请求数为 0。
- 未执行文件上传、git push、生产发布、公开发布、支付、凭据修改或对外消息发送。

## 9. 本地 Windows 备份

- 环境：`MYREMOTEPC`
- 目标目录：`F:\我的小程序\pdf-watermark-tool`
- 状态：`success`
- 尝试时间：2026-12-03T23:26:00+08:00
- 完成时间：2026-12-03T23:27:15+08:00
- 校验：`Get-FileHash -Algorithm SHA256` 与云端 `sha256sum` 一致。
- 必备份 HTML：`pdf-watermark-tool_v1.13.0.html`，3,277,389 bytes，SHA-256 `1063c7fca9b40b745d720a18d22888df8c977b198f009cf2b755067014af1d1d`。
- 首次备份 README：`readme-（v1.13.0）.md`，6,893 bytes，SHA-256 `6ae2d3a6349de3b4b8fb0d39fca95f0da27252f35248a604de02a9dbe40b0ac3`。
- 报告目录：`F:\我的小程序\pdf-watermark-tool\v1.13.0-reports\`，已下载验证报告、实施记录、测试输出、manifest 和升级方案。
- 因首次下载后补充本备份说明，最终版 README/验证报告/实施记录将按冲突保护规则另存为 `_retry` 文件；首次文件保留不覆盖。详细文件哈希以 `run-log.json` 的 `local_backup` 对象为准。
