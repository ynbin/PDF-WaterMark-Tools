# v1.16.0 验证报告：PDF 加密与完整性指纹（手动安全升级）

- 版本：v1.16.0（手动升级，非定时触发；`completed_triggers` 保持 7）
- 触发：用户 2026-12-06 报告“v1.15 生成的 PDF 未加密、可任意编辑文字”，诊断后用户回复“同意”推荐组合
- 验证时间：2026-12-06 01:00–01:40 +08:00
- 验证环境：云电脑 `vm`（Linux），Chromium `/usr/local/bin/chromium`，Playwright Python，Node v22.23.4，Python 3.12.11，pypdf 5.9.0，pikepdf 10.5.1，reportlab 4.4.1
- 被测文件：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 版本化副本：`pdf-watermark-tool_v1.16.0.html`
- SHA-256：`72c7b8990f0c9f04b4d468f322d828bb10d6cc437fd1130804b423c1a5bf59e1`
- 文件大小：3,385,261 bytes

## 1. 静态检查

命令：从 HTML 提取全部 `<script>` 块到临时目录，逐块 `node --check`，并统计外部引用与版本残留。

结果（真实输出见 `static-check-output.txt`）：

- 内联 script 块：14 个（v1.15 为 13 个，新增 `@pdfsmaller/pdf-encrypt` UMD 块）。
- `node --check`：全部通过，`node_check_fail=0`；应用脚本与 UMD 块均通过。
- 外部 script `src`：真实标签 0。正则命中的 2 处 `<script src="pdf-lib.min.js">`、`<script src="pdf-encrypt.umd.js">` 位于 UMD 头部注释的使用示例文本（HTML 第 1743–1744 行，闭合标签已转义为 `<\/script>`），不是 DOM 标签，不发起请求。
- 外部 link `href`：真实外链 0；唯一 `<link rel="icon" href="data:image/png;base64,...">` 为内联 data URI 图标。
- 外部 CSS `url(http(s)://...)`：0。
- 版本残留：`v1.15.0` 出现 0 次，`v1.16.0` 出现 6 次（版本元素 1 + 3 处 fallback + 文案/注释 2）。
- UMD 块内未转义 `</script>` 计数为 0，无 HTML script raw-text 截断。
- 结论：保持单文件、原生 JS、CSS/JS/图标/加密库内联和默认零外部网络依赖。

## 2. 选型前置实测（加密库可行性）

隔离构建目录 `/tmp/v116-build` 安装 `@pdfsmaller/pdf-encrypt@1.2.0`、`pdf-lib-encrypt@1.0.2`、`esbuild`。

### 2.1 Node 往返（`evidence/test-encrypt.mjs` + `evidence/verify-encrypt.py`）

生成三类产物并用 pypdf/pikepdf 交叉验证：

- user+owner 密码：V5/R6/Length256，`/P=-1852`；user 密码打开后 modify/extract/annotation/form/assembly 均为 False，打印 True；正确密码 code=1，错误密码 code=0。
- permissions-only（空 user 密码 + owner 密码）：V5/R6/256，`/P=-1852`，空密码可打开但权限受限。
- user-only（仅 user 密码）：`/P=-4`，权限位全允许（符合“仅打开密码、不声明权限”语义）。

### 2.2 浏览器 file:// 最小实测（`evidence/browser-test.html` + `evidence/run-browser-test.py`）

Chromium 下 `isSecureContext=true`、`crypto.subtle` 可用、`window.PDFEncrypt` 为 object、无 pageerror；产物 `browser-enc.pdf` 经 pypdf/pikepdf 验证为 AES-256、正确/错误密码与 `/P` 权限位均正确。确认 file:// 双击场景可用。

## 3. 专项端到端测试（`e2e-v116.py`，34/34 通过）

命令：

```bash
python3 e2e-v116.py > e2e-output.txt 2>&1   # 退出码 0，total=34 passed=34 failed=0
```

测试以 Playwright + Chromium 以 file:// 打开最终 HTML，上传 reportlab 带文字 PDF（`/tmp/pdf-encrypt-check/sample-text.pdf`），真实点击生成、下载产物并用 pypdf/pikepdf 回读。分组结果：

### 3.1 默认不加密回归（Case 1，7 项）

- `default-not-encrypted`：默认模式产物 `is_encrypted=False`，142,464 bytes，与 v1.15 图片型输出一致。
- `default-sha256-format`：SHA-256 为 64 位十六进制。
- `default-detail-sha256-match`：详情弹窗指纹与下载文件字节哈希一致。
- `default-detail-plain-label`：详情显示“未加密（图片化水印）”。
- `default-csv-has-sha-column`：CSV 含“SHA-256指纹”列且值一致。
- `default-csv-plain-label`：CSV 加密状态为“未加密”。
- `default-no-external-request` / `default-no-pageerror`：无 http/https 请求、无页面错误。

### 3.2 AES-256 打开密码（Case 2，13 项）

- `open-is-encrypted`：产物 `is_encrypted=True`。
- `open-correct-password`：正确密码解密 code=2（user/owner 均可）。
- `open-wrong-password-rejected`：错误密码 code=0。
- `open-aes256-v5r6`：pikepdf 读取 `/Encrypt` 为 V=5、R=6、Length=256（AES-256）。
- `open-no-preview-buttons`：加密结果行不渲染 `.js-view-pdf` / `.js-open-pdf` 应用内预览按钮。
- `open-detail-sha256-match`：详情指纹与最终下载密文字节一致（`eb9c772f…`）。
- `open-detail-encrypted-label`：详情显示“已加密（AES-256 打开密码）”。
- `open-csv-encrypted-row`：CSV 含“已加密(AES-256)”“AES-256”与一致指纹。
- `open-csv-no-password`：CSV 不含测试密码。
- `open-zip-manifest-meta`：ZIP `manifest.json` 条目 `encrypted=true`、`encryptionMode=open-password`、`encryptionAlgorithm=AES-256`、`sha256` 与文件一致。
- `open-zip-not-encrypted-container`：manifest 顶层 `zipEncryption=false`（ZIP 容器不加密，包内 PDF 加密）。
- `open-manifest-no-password`：manifest 不含密码。
- `open-localstorage-no-password`：localStorage 不含密码。
- `open-no-external-request` / `open-no-pageerror`：零外部请求、无页面错误。

### 3.3 前端校验拦截（Case 3，3 项）

- `validate-short-password-blocks`：打开密码 `123` 时 runBtn 禁用，字段下方提示“密码至少 6 个字符”。
- `validate-mismatch-blocks`：两次密码不一致时 runBtn 禁用，提示“两次输入的密码不一致”。
- `validate-owner-short-blocks`：权限模式所有者密码过短时同样拦截。
- 附 `validate-no-pageerror`：校验过程无页面错误。

### 3.4 权限声明模式（Case 4，8 项）

- `perm-is-encrypted`：产物已加密。
- `perm-empty-user-password-opens`：空用户密码可直接打开（code=1），符合“无打开提示、仅声明权限”。
- `perm-flags-modify-copy-denied`：pikepdf `allow.modify_other/extract/modify_annotation/modify_assembly` 均为 False，`modify_form` 亦为 False。
- `perm-print-allowed`：`print_lowres/print_highres` 均为 True（默认允许打印）。
- `perm-owner-password-opens`：所有者密码可打开。
- `perm-detail-label`：详情显示“已加密（AES-256 打开密码）”。
- `perm-no-pageerror`：无页面错误。

> 说明：权限位（`/P`）为阅读器自觉执行的 advisory 声明，可被高级工具绕过；真正内容机密性由 AES-256 打开密码保证。该边界已在 UI 说明、实施记录与本报告中如实声明。

## 4. 边界与负向测试（`e2e-v116-edge.py`，4/4 通过）

命令：`python3 e2e-v116-edge.py > edge-output.txt 2>&1`（退出码 0，total=4 passed=4 failed=0）

- `utf8-overlong-blocked`：128 个汉字（384 UTF-8 字节）被拦截，提示“密码过长：AES-256 最多 127 个 UTF-8 字节”，runBtn 禁用。
- `encrypt-failure-no-plaintext-download`：注入 `window.PDFEncrypt.encryptPDF` 抛错后，结果区无成功下载链接（`success_links=0`），出现 1 个失败行（`fail_rows=1`），**未回退输出明文 PDF 冒充成功**。
- `encrypt-failure-status-shown`：状态显示“完成，成功 0 个，失败 1 个”。
- `encrypt-failure-no-uncaught-pageerror`：加密异常被既有 catch 正常捕获，无未捕获 pageerror。

## 5. v1.15.0 回归冒烟（`regression-smoke_test.py`，通过）

命令：`python3 regression-smoke_test.py > regression-output.txt 2>&1`（退出码 0，输出 `SMOKE_TEST_PASSED`）

该脚本由 v1.15.0 回归副本更新而来：版本断言改为 `v1.16.0`，并把 `PDFEncrypt` 纳入全局依赖检查（`pdfjsLib/PDFLib/PDFEncrypt/XLSX/html2canvas/MiniZip/Watermark/Converter/OfflineDL/I18n`）。覆盖：

- 引擎全局对象与 MiniZip/Converter 可用性、JSZip 仍为 undefined；
- 快捷键帮助、Esc、`?`、`/` 聚焦；
- 导入预检（不支持文件、系统文件、空文件、重复文件）；
- 3 个成功 PNG + 1 个损坏 PNG 的批量生成（3 个 PDF 下载链接、1 个失败行）；
- 结果筛选、关键词搜索与筛选偏好持久化；
- 移动端 390×844 无横向溢出、主按钮可点、帮助弹窗不超宽；
- 协作式取消在当前文件边界停止并保留已完成结果。

结论：v1.15.0 既有主流程（含 ZIP manifest、键盘排序、失败重试、完成通知、重复指纹等）在默认 `none` 模式下未被破坏。

## 6. 归档一致性检查

- 工作主文件与 `pdf-watermark-tool_v1.16.0.html` 字节一致，SHA-256 均为 `72c7b8990f0c9f04b4d468f322d828bb10d6cc437fd1130804b423c1a5bf59e1`，3,385,261 bytes。
- 版本目录由 `version_store.py record v1.16.0` 创建，方案、实施记录与本报告传入归档；`manifest.json`、`versions.json`、`INDEX.md` 由脚本生成/更新。
- 全角括号 README `readme-（v1.16.0）.md` 双写到项目根与 `upgrade-versions/versions/v1.16.0/`。
- 测试脚本（`e2e-v116.py`、`e2e-v116-edge.py`、`regression-smoke_test.py`）与真实输出（`e2e-output.txt`、`edge-output.txt`、`regression-output.txt`、`static-check-output.txt`）及选型证据（`evidence/`）复制进版本目录。
- `code-snapshot.tar.gz` 在 README 与测试资产写入后用 `snapshot --force` 重建，确保快照包含版本 README。
- `run-log.json` 仅向 `manual_runs` 追加 v1.16.0 手动运行记录，`completed_triggers` 保持 7、`runs` 保持 7 条不追加；`schedule-plan.json` 更新 current/latest 与 last_manual_*，保留 last_scheduled_* 与 completed_triggers。

## 7. Windows 本地备份

- 环境：`MYREMOTEPC`（Windows PowerShell 7.6.4）。
- 目标目录：`F:\我的小程序\pdf-watermark-tool`。
- 备份在云端归档完成后执行：通过下载 URL 将 `pdf-watermark-tool_v1.16.0.html`、`readme-（v1.16.0）.md` 与 `v1.16.0-reports/` 子目录（验证报告、实施记录、manifest、方案、测试脚本与输出、证据）下载到 F 盘，并用 `Get-FileHash -Algorithm SHA256` 与云端 `sha256sum` 逐项比对。
- 最终状态、文件字节数与 SHA-256 以 `upgrade-versions/run-log.json` 中 v1.16.0 手动运行记录的 `local_backup` 对象为准；若文档在首次下载后更新导致哈希变化，按冲突保护规则保留旧副本并将最终文件另存为 `_retry` 后缀，不覆盖旧文件。
- 备份为副本，不替代云端版本目录与 `code-snapshot.tar.gz`；不覆盖或删除 F 盘既有版本。

## 8. 已知限制与安全边界

- 权限声明（owner 密码 + `/P` 位）主要靠阅读器自觉执行，可被绕过；真正内容加密依赖 AES-256 打开密码。
- 图片化 + 水印只能阻止普通文本选择，不能阻止 OCR、截图、图像编辑或替换页面；SHA-256 仅检测篡改，不阻止修改。
- ZIP 容器本身不加密（MiniZip 不支持 ZIP 加密），包内每个 PDF 独立加密。
- 密码不保存、不找回；遗忘打开密码无法恢复 PDF 内容。
- 加密 PDF 无法用现有应用内 pdf.js 预览器无密码打开，UI 已拦截并提示下载后用支持 AES-256 的阅读器打开；下载与系统分享不受影响。
- 本次为手动升级，未创建/修改定时任务；未执行 git push、生产发布、公开发布、删除用户数据、支付、凭据修改或对外消息发送。

## 9. 最终结论

v1.16.0 已完成 v1.5 以来 PDF 加密现状诊断、方案评估、实现、静态检查、34 项专项 E2E、4 项边界/负向测试与 v1.15 回归冒烟；默认模式保持向后兼容，可选 AES-256 打开密码、权限声明与 SHA-256 完整性指纹均经 pypdf/pikepdf 与浏览器实测验证。在云端单文件离线约束下可安全归档。
