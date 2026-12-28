# v1.15.0 验证报告

- 版本：v1.15.0
- 触发：第 7 次定时触发（7/7）
- 验证时间：2026-12-05 23:10–23:40 +08:00
- 验证环境：云电脑 `vm`，Chromium 146.0.7680.31，Playwright Python，Node v22.23.4，Python 3.12.11
- 被测文件：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 版本化副本：`pdf-watermark-tool_v1.15.0.html`
- SHA-256：`a1e1ab6ddb5905d692c637d5a1c2a0380d35feb5e7cdaf307022a09c51aa6da6`
- 文件大小：3,305,849 bytes

## 1. 静态检查

命令：

```bash
python3 - <<'PY'
# 从 pdf-watermark-tool.html 提取 13 个 <script> 块到 /tmp/v115-check/
# 然后逐块执行：
node --check /tmp/v115-check/script-*.js
PY
```

结果：

- 内联 script 块：13 个。
- `node --check`：全部通过，`node_check_fail=0`。
- 外部 script `src`：`[]`。
- 外部 link `href`：`[]`。
- 外部 CSS `url(http(s)://...)`：`[]`。
- 结论：通过；仍保持单文件、原生 JS、CSS/JS/图标内联和默认零外部网络依赖。

真实输出见 `static-check-output.txt`。

## 2. 专项冒烟测试

命令：

```bash
cd /tmp/v115-stage/v1.15.0
python3 smoke_test.py > smoke-output.txt 2>&1
```

结果：

- 退出码：0。
- 输出：`SMOKE_TEST_PASSED`。
- 覆盖项：
  1. 页面版本标识为 v1.15.0，新增 `#autoRetryFailed`、`#completionNotify` 控件存在。
  2. 中英文切换后新控件文案正确。
  3. 键盘 Alt+↓ 将 `alpha.png,zeta.png` 变为 `zeta.png,alpha.png`，Alt+↑ 可恢复。
  4. 两个字节相同、文件名不同的 PNG 在队列体检中出现“1 组内容相同文件”和两个源文件名，且提示不会自动删除。
  5. 注入首次 `Converter.fileToCanvases` 瞬时失败后，开启自动重试，最终生成 1 个成功 PDF，`window.__retryCalls >= 2`，无失败结果行。
  6. 注入假 `window.Notification` 后，完成批次触发 1 次通知，标题为“水印处理完成”，正文包含“成功 1 个”。
  7. 全部结果 ZIP 中存在 `manifest.json`，JSON 字段 `appVersion=v1.15.0`、`schema=1`、`entryCount=1`，条目 source/output/status/bytes 与实际 PDF 一致。
  8. 选中结果 ZIP 同样包含 `manifest.json`，条目数为 1。
  9. 测试期间未发现 http/https 外部请求，无 pageerror。

真实输出见 `smoke-output.txt`。

## 3. 回归冒烟测试

命令：

```bash
cd /tmp/v115-stage/v1.15.0
python3 regression-smoke_test.py > regression-output.txt 2>&1
```

结果：

- 退出码：0。
- 输出：`SMOKE_TEST_PASSED`。
- 覆盖项：
  - 引擎全局对象和 MiniZip/Converter 可用性；
  - 快捷键帮助、Esc、`?`、`/` 聚焦；
  - 导入预检：不支持文件、系统文件、空文件、重复文件；
  - 3 个成功 PNG + 1 个损坏 PNG 的批量生成；
  - 结果筛选、关键词搜索和筛选偏好持久化；
  - 移动端 390×844 无横向溢出、主按钮可点、帮助弹窗不超宽；
  - 协作式取消在当前文件边界停止并保留已完成结果。
- 结论：v1.14.0 既有主流程未被破坏。

真实输出见 `regression-output.txt`。

## 4. 归档一致性检查

- 工作主文件与 `pdf-watermark-tool_v1.15.0.html` 字节一致，SHA-256 均为 `a1e1ab6ddb5905d692c637d5a1c2a0380d35feb5e7cdaf307022a09c51aa6da6`。
- 版本目录由 `version_store.py record` 创建，方案、实施记录和本报告均传入归档。
- 版本 README 将在 record 后写入版本目录并复制到项目根目录，文件名为严格全角括号格式 `readme-（v1.15.0）.md`。
- `code-snapshot.tar.gz` 将在 README 写入后重建，确保快照包含版本 README。

## 5. Windows 本地备份

- 环境：`MYREMOTEPC`（Windows PowerShell 7.6.4）。
- 目标目录：`F:\我的小程序\pdf-watermark-tool`。
- 尝试时间：2026-12-05T23:21+08:00；HTML 与报告下载完成时间：2026-12-05T23:22:56+08:00。
- 状态：`success`（HTML、版本 README 与报告子目录已下载并通过 `Get-FileHash -Algorithm SHA256` 比对；若文档在首次下载后更新导致哈希变化，按冲突保护规则保留旧副本并将最终文件另存为 `_retry` 后缀，最终路径与哈希以 `run-log.json` 当次 run 的 `local_backup` 对象为准）。
- 校验结果：
  - `pdf-watermark-tool_v1.15.0.html`：3,305,849 bytes，`a1e1ab6ddb5905d692c637d5a1c2a0380d35feb5e7cdaf307022a09c51aa6da6`。
  - `v1.15.0-reports/verification-report.md`：4,736 bytes，`174bafbdac937d47cf1a7beb9a1c27694a0f7bd1fd2fe22c057a51a5211620a0`。
  - `v1.15.0-reports/implementation-notes.md`：8,129 bytes，`44306112072d2d0b53f78a9b9a4f9d4d8b0c55f63e8e389ec6825443e9cc3669`。
  - `v1.15.0-reports/manifest.json`：1,168 bytes，`5855dce5a9a51210809d8038883d3fe0239a5e7965c4389d4fbc7eb9ae611287`。
  - `v1.15.0-reports/upgrade-plan.md`：10,813 bytes，`ec054346c1e674da6e2d0408108dc6de26dc67b457c6365ca48d161eda4adf3e`。
  - `v1.15.0-reports/smoke_test.py`：11,476 bytes，`a335e3cb471e5be350d924ea5125b8816c7615fc19a20f57f728021eb5748117`。
  - `v1.15.0-reports/regression-smoke_test.py`：12,631 bytes，`e790016ebf78c5cbe311b8d87018a5d799d7ff794029a0b71ac273db2d4e70c3`。
  - `v1.15.0-reports/smoke-output.txt`：18 bytes，`e69fd31251079d01f18cc667c3a127cdb2dfb4d54df084943c9d6ef29abc77a0`。
  - `v1.15.0-reports/regression-output.txt`：18 bytes，`e69fd31251079d01f18cc667c3a127cdb2dfb4d54df084943c9d6ef29abc77a0`。
  - `v1.15.0-reports/static-check-output.txt`：153 bytes，`5723c60d36cee342389ed2c5dbd8c8c2f8ae3d68f0787a18d9a374c1df2b1010`。
- 未覆盖或删除 F 盘既有版本；v1.15.0 使用独立文件名和 `v1.15.0-reports` 子目录。

## 6. 已知限制

- 自动重试仅接入“开始生成”主流程；手动重试失败项不自动重试。
- 完成通知依赖浏览器 Notification 权限；不支持或被拒绝时降级为页面状态。
- 内容指纹为本地 SHA-256 顺序计算，只警告不自动处理；超大文件可能增加内存占用。
- ZIP manifest 只记录实际进入 ZIP 的成功条目；失败项仍通过页面结果和 CSV 追踪。
- 移动端触摸拖拽排序未在本版本实现，现有上移/下移按钮可兜底。

## 7. 最终结论

v1.15.0 已完成方案、实现、静态检查、专项冒烟和回归冒烟；在云端单文件离线约束下可安全归档。未执行生产部署、强制推送、删除用户数据、支付、凭据修改或对外消息发送。
