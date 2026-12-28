# v1.16.0 实施记录：PDF 加密与完整性指纹（手动安全升级）

- 版本：v1.15.0 → v1.16.0（新增向后兼容功能，MINOR）
- 触发方式：用户 2026-12-06 报告“今天测试 v1.15 时发现 PDF 未加密、可任意更改编辑 PDF 文字”；完成 v1.5 以来全量诊断并给出方案后，用户回复“同意”，按推荐组合执行一次**手动 v1.16.0 升级**。**非定时任务触发，未创建/修改任何定时任务，`completed_triggers` 保持 7，`runs` 不追加。**
- 基线：`pdf-watermark-tool_v1.15.0.html`，3,305,849 bytes，SHA-256 `a1e1ab6ddb5905d692c637d5a1c2a0380d35feb5e7cdaf307022a09c51aa6da6`
- 最终工作主文件：`pdf-watermark-tool.html`，3,385,261 bytes，SHA-256 `72c7b8990f0c9f04b4d468f322d828bb10d6cc437fd1130804b423c1a5bf59e1`
- 版本化副本：`pdf-watermark-tool_v1.16.0.html`（与工作主文件字节一致，SHA-256 相同）
- 实施时间：2026-12-06 01:00–01:40 +08:00
- 环境：云电脑 `vm`（Linux），Node v22.23.4、npm 10.9.9、Python 3.12.11、Playwright Python、Chromium `/usr/local/bin/chromium`、pypdf 5.9.0、pikepdf 10.5.1、reportlab 4.4.1

## 1. 问题诊断结论（v1.5 以来全量核查）

1. 对 v1.5.0、v1.6.0–v1.15.0 共 11 个 HTML 提取 `async function canvasesToPdf` 并规范化空白后哈希完全一致（`01666150d6daddc1`，863 字符）：所有版本均为 pdf.js 逐页渲染 Canvas → `canvas.toDataURL('image/jpeg',0.92)` → `doc.embedJpg` → `page.drawImage` → `doc.save()`，**从未调用任何加密 API**；pdf-lib 的 `save()` 不支持密码参数，`userPassword` 会被静默忽略。
2. v1.5 与 v1.15 的 UI/注释均明确写过“网页版不提供 PDF 权限密码，但水印烧进像素、文字不可选”。因此“PDF 未加密”**不是 v1.15 回归，而是自 v1.5 起从未实现写入加密**。
3. v1.15 动态实测（Playwright + Chromium 打开 v1.15.0，上传 reportlab 带文字 PDF 并下载产物）：`pdfinfo Encrypted: no`、pypdf `is_encrypted=False`、pikepdf 无 `/Encrypt`、页面内容流仅 92 bytes 且无 `BT/Tj/TJ` 文本操作符、`image_count=1`、`pdftotext` 仅换页符。即输出是**单页 JPEG 图片型 PDF，没有可直接编辑的文本层**；用户所称“文字可任意编辑”更可能来自编辑器 OCR 重排、在图片上叠加文本/替换页面，或测试时打开了原始输入 PDF。用户未补充原始/输出文件与编辑器名称，不阻塞已获同意的安全增强。
4. 安全边界已向用户说明并被接受：AES-256 打开密码是真正内容加密；owner 密码 + `/P` 权限位主要靠阅读器自觉执行、可被绕过；图片化 + 水印只能阻止普通文本选择，不能阻止 OCR、截图、图像编辑或替换页面；SHA-256 可检测篡改但不阻止修改。

## 2. 选型与前置实测

- 候选 A（仅改文案 + 强化图片化）28 分、候选 B（内联 `@pdfsmaller/pdf-encrypt@1.2.0` UMD + AES-256 打开密码 + 权限声明 + SHA-256）38 分、候选 C（替换为 `@cantoo/pdf-lib` fork）28 分；**选定 B**。
- 备选 `pdf-lib-encrypt@1.0.2` 为 ESM only、owner=user、无独立权限密码，列为后续备选，本次未采用。
- `@pdfsmaller/pdf-encrypt@1.2.0`（MIT）UMD 全局 `PDFEncrypt`，读取全局 `PDFLib`，peer pdf-lib 已内联 1.17.1；默认 AES-256（V5/R6/Length256），支持 user/owner 密码与细粒度权限，空 user 密码 + owner 密码可仅声明权限，Web Crypto 实现，file:// 实测可用。
- Node 往返脚本 `evidence/test-encrypt.mjs` 生成 user+owner、permissions-only、user-only 三类产物，`evidence/verify-encrypt.py` 用 pypdf/pikepdf 验证：user+owner 与 permissions-only 均 V5/R6/256、`/P=-1852`，user 密码打开后 modify/extract/annotation/form/assembly 均 False、打印 True；user-only `/P=-4` 全允许；正确密码 code=1、错误密码 code=0。
- 浏览器 file:// 最小实测 `evidence/browser-test.html` + `evidence/run-browser-test.py`：`isSecureContext=true`、`crypto.subtle` 可用、`window.PDFEncrypt` 为 object、无 pageerror，产物经 pypdf/pikepdf 验证 AES-256、正确/错误密码与 `/P` 均正确。

## 3. 实际改动清单（补丁脚本 `evidence/apply-v116.py`，断言式可复现）

补丁从 v1.15.0 基线（`/tmp/v116-build/before-v116.html`，SHA 与 v1.15 一致）一次性重放，共 20 组替换 + UMD 内联 + 版本号，每组 old 锚点 count 校验，任一不匹配即在写文件前退出。

1. **CSS**：新增“PDF 加密与完整性”安全卡片、密码字段、权限复选与错误提示样式，沿用钢印档案室视觉变量。
2. **输出区 UI**：新增安全卡片，含加密方式 select（`none` 默认 / `open-password` / `permissions`）、打开密码 + 确认、所有者密码 + 确认、6 个权限复选（打印默认允许；复制、修改、批注、表单、组装默认关闭）与说明 note；静态 `out.note` 更新。
3. **中英文 i18n**：新增 `sec.security`、`security.*`、`err.encryptLib`、`status.pdfEncryptedPreview`、`detail.encryption`、`detail.sha256`、`csv.encrypted`、`csv.plain`、`security.resetNote` 等键，并更新 `out.note` 与 `resetAllConfirm` 文案。
4. **应用脚本引用与状态**：`el`/`errEls` 增加安全字段引用；`readOpts()` 增加 `security: collectSecuritySettings()`；安全设置不进入 localStorage 持久化（仅当次内存），配置导入导出天然不含密码。
5. **安全函数块**：`collectSecuritySettings()`、`utf8ByteLength()`、`validateSecuritySettings()`（密码 6–128 字符且 UTF-8 ≤127 字节、两次一致、权限模式要求 owner 密码）、`updateSecurityFields()`（按模式显隐字段）、`initSecurityFields()`、`sha256Hex()`、`applyPdfEncryption()`（调用 `PDFEncrypt.encryptPDF`，默认 AES-256，空 user 密码仅声明权限）。
6. **校验接入**：`validate()` 在错误元素 DOM 同步**之前**合并 `validateSecuritySettings()` 结果，使字段下方错误文案与 runBtn 禁用状态一致（见第 4 节偏差修复）。
7. **CSV**：表头与每行新增“加密状态 / 加密算法 / SHA-256 指纹”三列；未加密行标注“未加密”。
8. **结果详情弹窗**：新增“加密状态”“SHA-256 指纹”两行，`populateResultDetail()` 填充；加密项显示算法与模式。
9. **应用内预览拦截**：`openPdfViewer()` 对 `item.encrypted` 拦截并提示下载后用支持 AES-256 的阅读器打开；`renderResults()` 对加密项不渲染“预览 / 应用内预览”按钮（保留下载与系统分享）。
10. **ZIP manifest**：顶层新增 `zipEncryption:false` 与 `pdfEncryption` 说明；每个 entry 新增 `encrypted / encryptionMode / encryptionAlgorithm / sha256`。MiniZip 不支持 ZIP 容器加密，故 ZIP 本身不加密，包内 PDF 逐文件加密。
11. **生成主流程**：`processFileItem()` 在 `canvasesToPdf` 产出并校验 `%PDF` 头后，按模式加密 → 对**最终加密字节**计算 SHA-256 → 再建 blob；加密异常进入既有 catch 失败分支，**不回退输出明文**；成功返回对象新增 `sha256 / encrypted / encryptionMode / encryptionAlgorithm / encryptionPermissions`（不含密码）。
12. **启动与版本**：启动区调用 `initSecurityFields()`；版本元素与 3 处 fallback 统一升至 `v1.16.0`（`v1.15.0` 残留 0，`v1.16.0` 出现 6 次）。
13. **UMD 内联**：`@pdfsmaller/pdf-encrypt@1.2.0` UMD（59,251 bytes）内联为新 `<script>` 块，头部注释中 3 处字面 `</script>` 转义为 `<\/script>`，避免 HTML script raw-text 截断。

## 4. 实施偏差与修复

- **偏差（已修复）**：首版补丁把安全校验合并放在 `validate()` 末尾、错误元素 DOM 同步循环之后，导致 `validate()` 返回 false（runBtn 正确禁用）但密码错误文案未写入字段下方。E2E 用例 `validate-short-password-blocks` 等 3 项捕获该问题。修复方式：将 `securityErrors` 合并前移到 `errEls` 同步循环之前，从 v1.15 基线重放补丁（删除多余的“晚合并移除”替换），重跑 34+4 项 E2E 全部通过。
- **测试脚本问题（已修复，非产品缺陷）**：详情弹窗关闭等待误用 `wait_for_selector('#resultDetailModal[hidden]')`（默认等待 visible，而 hidden 元素不可见导致超时），改为 `wait_for_function(...hidden === true)`。
- 补丁脚本 `evidence/apply-v116.py` 与最终文件一致，可从 `before-v116.html`（=v1.15.0）重放复现。

## 5. 关键决策与安全约束

- **默认 `none` 模式**：保持 v1.15 行为（图片型、未加密），保证向后兼容与回归；用户需主动选择加密模式。
- **密码不落盘**：密码仅存在于当次生成内存 `opts.security`；不写入 localStorage、CSV、ZIP manifest、run-log、历史记录、控制台或结果对象；批量共用同一密码；E2E 断言 CSV/manifest/localStorage 均不含测试密码。
- **SHA-256 计算时机**：在最终加密字节上计算（加密模式下即密文 PDF 字节），与实际下载文件字节一致；详情、CSV、ZIP manifest 三处指纹一致。
- **加密失败不回退**：加密库抛错时该文件进入失败结果行、不产生成功下载链接（E2E 注入 `encryptPDF` 抛错验证 `success_links=0`、`fail_rows=1`、状态“成功 0 个，失败 1 个”、无未捕获 pageerror）。
- **权限位是 advisory**：owner 密码 + `/P` 位主要靠阅读器自觉执行，可被高级用户绕过；真正的内容机密性由 AES-256 打开密码保证。UI 与 README 均如实说明，不夸大“不可更改”。
- **ZIP 容器不加密**：MiniZip 不支持 ZIP 加密；ZIP 内每个 PDF 已独立加密，ZIP 本身仅作打包容器。
- **不创建定时任务**：本次为用户主动发起的手动升级；未调用任何 cron 工具，`completed_triggers=7` 与 7 条 `runs` 保持不变。

## 6. 验证与证据

- 静态检查：14 个内联 script 块 `node --check` 全部通过（`node_check_fail=0`）；真实外部 script/link 标签为 0，favicon 为 data URI，外部 CSS http 引用为 0；详见 `static-check-output.txt`。
- 专项 E2E：`e2e-v116.py` 34/34 通过（默认回归、AES-256 打开密码、权限声明、前端校验、SHA-256 三处一致、CSV/ZIP manifest、预览拦截、密码不落盘、零外部请求、无 pageerror）；输出 `e2e-output.txt`。
- 边界/负向：`e2e-v116-edge.py` 4/4 通过（超长 UTF-8 拦截、加密失败零明文下载）；输出 `edge-output.txt`。
- 回归：`regression-smoke_test.py`（由 v1.15 回归副本更新版本断言为 v1.16.0 并把 `PDFEncrypt` 纳入全局依赖检查）输出 `SMOKE_TEST_PASSED`；输出 `regression-output.txt`。
- 选型证据：`evidence/test-encrypt.mjs`、`evidence/verify-encrypt.py`、`evidence/browser-test.html`、`evidence/run-browser-test.py`。

## 7. 遗留问题与非目标

- ZIP 容器级加密、数字签名/证书、密码找回、密码强度计、记住加密模式（仅记模式不记密码）顺延后续版本。
- 权限声明（`/P`）无法阻止刻意绕过；图片化水印无法阻止 OCR、截图、图像编辑或替换页面；SHA-256 仅检测篡改，不阻止修改。
- 未回填修改 v1.5–v1.15 不可变归档；历史版本保持原样，诊断结论写入本版报告与 CHANGELOG。
- 未执行 git push、生产发布、公开发布、删除用户数据、支付、凭据修改或对外消息发送。

## 8. 回滚

1. 云端快速回滚：用 `pdf-watermark-tool_v1.15.0.html` 覆盖工作主文件 `pdf-watermark-tool.html`。
2. 版本目录回滚：使用 `upgrade-versions/versions/v1.15.0/code-snapshot.tar.gz` 恢复。
3. Windows 本地回滚：使用 `F:\我的小程序\pdf-watermark-tool\pdf-watermark-tool_v1.15.0.html`。
4. v1.16.0 自身归档位于 `upgrade-versions/versions/v1.16.0/`；若需撤销，不删除历史版本，只需把工作主文件切回 v1.15.0。若 v1.16 已 record，版本目录保持不可变，修正另起补丁版本。
