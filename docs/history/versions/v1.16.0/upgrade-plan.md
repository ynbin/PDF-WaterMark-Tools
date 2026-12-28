# v1.16.0 升级方案：PDF 加密与完整性指纹（手动升级）

- 版本：v1.15.0 → v1.16.0（新增向后兼容功能，MINOR）
- 触发方式：用户 2026-12-06 主动报告“v1.15 生成的 PDF 未加密、可任意编辑文字”，经诊断后用户回复“同意”推荐组合；**非定时任务触发，不创建新的定时任务，completed_triggers 保持 7**。
- 目标项目：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版`
- 工作主文件：`pdf-watermark-tool.html`（离线单文件，file:// 可用，不做公开发布）

## 1. 问题诊断（v1.5 以来全量核查结论）

1. 对 v1.5.0、v1.6.0–v1.15.0 共 11 个 HTML 提取 `async function canvasesToPdf` 并规范化空白后哈希完全一致（`01666150d6daddc1`，863 字符）：所有版本均为 pdf.js 渲染 Canvas → JPEG → pdf-lib `embedJpg` → `drawImage` → `doc.save()`，**从未调用任何加密 API**；`doc.save()` 无 password 参数。
2. v1.5 与 v1.15 的 UI/注释均明确写过“网页版不提供 PDF 权限密码，但水印烧进像素、文字不可选”。因此“PDF 未加密”不是 v1.15 回归，而是自 v1.5 起从未实现写入加密。
3. v1.15 动态实测（Playwright + Chromium 打开 v1.15.0，上传带文字 PDF，下载产物）：`pdfinfo Encrypted: no`、pypdf/pikepdf 无 `/Encrypt`、页面内容流无文本操作符（`BT/Tj/TJ`）、仅 1 张 JPEG 图片。即输出是**图片型 PDF，没有可直接编辑的文本层**；“可任意编辑文字”更可能来自编辑器 OCR 重排、图片上叠加文本/替换页面，或测试时打开了原始输入 PDF。用户未提供原始/输出文件与编辑器名称，不阻塞本次安全增强。
4. 边界（已向用户说明并被接受）：打开密码/AES 是真正内容加密；owner 密码 + `/P` 权限位主要靠阅读器自觉执行，可被绕过；图片化 + 水印只能阻止普通文本选择，不能阻止 OCR、截图、图像编辑或替换页面；SHA-256/哈希可检测篡改但不阻止修改。

## 2. 现状与约束

- 单文件离线 HTML，内联 pdf.js、pdf-lib 1.17.1、mammoth、SheetJS、MiniZip、应用脚本；运行时零外部网络依赖。
- 现有输出链路：`Converter.canvasesToPdf(canvases)` → Uint8Array → `OfflineDL.bytesToBlobUrl` → 下载/ZIP/分享；结果对象在 `processFileItem` 中构造，CSV、ZIP manifest、详情弹窗、应用内 PDF 预览器均消费 `item.bytes`。
- 密码安全约束：**密码不得写入 localStorage、CSV、manifest、run-log、历史记录、控制台或结果对象**；仅在当次生成的内存 `opts.security` 中传递；批量共用同一密码；加密失败必须让该文件失败，**不得回退输出未加密文件冒充成功**。
- MiniZip 不支持 ZIP 加密；ZIP 本身不加密，但包内每个 PDF 可独立加密。
- file:// 下 Chromium 将本地文件视为安全上下文，`crypto.subtle` 可用（已用最小页面实测：AES-256 加密产物经 pypdf/pikepdf 验证 V5/R6/256、正确密码可解、错误密码拒绝、`/P` 生效、无 pageerror）。

## 3. 候选方案与评分

评分维度：用户价值、可行性、回归风险、维护成本、可测试性、安全合规、回滚难度（1–5，5 最好）。

| 方案 | 内容 | 用户价值 | 可行性 | 回归风险 | 维护成本 | 可测试性 | 安全合规 | 回滚难度 | 合计 |
|---|---|---|---|---|---|---|---|---|---|
| A. 仅修正文案 + 强化图片化水印 | 不实现真加密，只改说明 | 2 | 5 | 5 | 5 | 4 | 2 | 5 | 28 |
| B. 内联 `@pdfsmaller/pdf-encrypt@1.2.0` UMD，新增可选 AES-256 打开密码 + 权限声明 + SHA-256 指纹 | 纯 JS、零依赖（peer pdf-lib 已内联）、file:// 实测通过、支持 user/owner 密码与细粒度权限 | 5 | 5 | 4 | 4 | 5 | 5 | 5 | 38 |
| C. 替换为 `@cantoo/pdf-lib` fork，用 `doc.encrypt()` | 功能全，但替换核心 pdf-lib 依赖，需重测全部 PDF 生成/字体/图片链路 | 5 | 3 | 2 | 3 | 4 | 5 | 3 | 28 |

备选库 `pdf-lib-encrypt@1.0.2`（ESM only、owner=user、无独立权限密码、依赖 Web Crypto）功能略弱且需打包，作为后续备选；本次选 B。

**最终选择 B**：在不替换现有 pdf-lib 的前提下，于最终字节产出后、建 blob 前调用加密库；加密与指纹均在本地完成，库以 UMD 内联，运行时无网络请求。

## 4. 本版本范围

### 4.1 纳入

1. 输出区新增“PDF 加密与完整性”卡片：
   - 加密方式：不加密（默认，保持 v1.15 行为）/ AES-256 打开密码（推荐）/ 仅权限声明（无打开密码，需所有者密码）。
   - 打开密码 + 确认；所有者密码 + 确认；权限复选（打印默认允许；复制、修改、批注、表单、组装默认关闭）。
   - 前端校验：密码至少 6 字符、AES-256 UTF-8 不超过 127 字节、两次一致；错误显示在字段下方。
2. `processFileItem` 在 `canvasesToPdf` 产出并校验 `%PDF` 头后：按模式加密 → 对**最终加密字节**计算 SHA-256 → 再建 blob；加密异常进入既有失败分支，不产生明文结果。
3. 结果对象新增 `sha256 / encrypted / encryptionMode / encryptionAlgorithm / encryptionPermissions`（不含密码）。
4. 结果详情弹窗新增“加密状态”“SHA-256 指纹”；CSV 新增“加密状态/加密算法/SHA-256指纹”三列；ZIP manifest 顶层记录 `zipEncryption:false` 与逐条目加密元数据和指纹。
5. 加密 PDF 拦截应用内预览与新窗口预览，提示下载后用支持 AES-256 的阅读器打开；下载链接与系统分享仍可用。
6. 更新 `out.note` 中英文案与 README 安全说明：图片化水印边界、打开密码与权限位差异、ZIP 不加密、SHA-256 用途、密码不保存。
7. 版本号升至 v1.16.0（HTML 版本元素与应用内 fallback）。
8. 内联加密库许可证（MIT）与版本记录到验证报告/实施记录。

### 4.2 非目标（拆到后续版本）

- ZIP 容器级加密（MiniZip 不支持；需引入新依赖或 WASM）。
- 数字签名/证书、密码找回、密码强度计、记住加密模式（仅记模式不记密码可作后续）。
- 回填修改 v1.5–v1.15 不可变归档（历史版本保持原样，诊断结论写入本版报告与 CHANGELOG）。
- 不创建/修改任何定时任务；不执行 git push、公开发布、删除数据、支付或对外发送。

## 5. 验收标准

1. 默认“不加密”：产物与 v1.15 行为一致（未加密、单页 JPEG 图片型、可下载、页数正确），回归冒烟通过。
2. 打开密码模式：pypdf/pikepdf/pdfinfo 识别为 AES-256（V5/R6/Length256）；正确密码可解密且文本/图片完整，错误密码被拒；两次不一致、短密码、超长 UTF-8 字节被前端拦截且不进入生成。
3. 权限声明模式：空用户密码可直接打开，`/P` 权限位生效（修改/复制/批注等为 false，打印 true）；所有者密码可打开并体现权限。
4. SHA-256 与最终下载文件字节一致；详情弹窗、CSV、ZIP manifest 三处一致；manifest/CSV/日志/localStorage 中不出现密码。
5. 加密项的应用内预览被拦截并给出明确提示；下载 blob 正常；无外部网络请求、无 pageerror。
6. v1.15 既有回归冒烟（ZIP 清单、键盘排序、失败重试、完成通知、重复内容指纹等）全部通过。
7. 归档：`version_store record v1.16.0`、版本化 HTML、全角 README 双写、INDEX/CHANGELOG/根 README/run-log.manual_runs/schedule-plan 更新、code-snapshot 重建、Windows F 盘备份尝试并如实记录。

## 6. 实施步骤与文件清单

1. 隔离构建目录 `/tmp/v116-build`（已装 `@pdfsmaller/pdf-encrypt@1.2.0`、`pdf-lib-encrypt@1.0.2`、`esbuild`）；Node 往返与浏览器 file:// 实测已通过。
2. 备份工作主文件到 `/tmp/v116-build/before-v116.html`；用可复现 Python 补丁脚本 `/tmp/v116-build/apply-v116.py` 对 `pdf-watermark-tool.html` 做断言式替换（HTML UI/CSS/i18n、应用 JS、UMD 内联）。
3. 提取补丁后应用脚本 `node --check` 语法校验；核对 UMD 内联无 `</script>` 截断。
4. Playwright 专项 E2E：默认回归、打开密码成功/错误/不一致/短密码、权限模式、SHA-256 一致性、CSV/manifest、预览拦截、无外部请求与 pageerror；pypdf/pikepdf/pdfinfo 交叉验证。
5. 运行 v1.15.0 回归冒烟脚本；修复发现的问题。
6. 归档与交付（见任务 #48）。

改动文件：
- `pdf-watermark-tool.html`（工作主文件，v1.16.0）
- `pdf-watermark-tool_v1.16.0.html`（版本化副本）
- `readme-（v1.16.0）.md`（根目录与 `upgrade-versions/versions/v1.16.0/` 双写）
- `upgrade-versions/INDEX.md`、`CHANGELOG.md`、`run-log.json`、`schedule-plan.json`、根 `README.md`
- `upgrade-versions/versions/v1.16.0/`：upgrade-plan.md、implementation-notes.md、verification-report.md、manifest.json、code-snapshot.tar.gz、测试脚本与证据

## 7. 测试计划

- 单元/往返：Node 生成 user+owner、permissions-only、user-only 三类 PDF，pypdf/pikepdf 验证（已完成，作为选型证据）。
- 浏览器最小实测：file:// 加载内联 UMD + pdf-lib，`crypto.subtle` 可用、产物 AES-256、权限位正确（已完成）。
- E2E：Playwright + Chromium 打开最终 HTML，上传 `/tmp/pdf-encrypt-check/sample-text.pdf`，覆盖验收标准 1–5。
- 回归：`upgrade-versions/versions/v1.15.0/regression-smoke_test.py`（参数化指向 v1.16 工作文件或副本）。
- 安全检查：grep 产物与运行时存储，确认密码不落盘；检查无外部 URL 请求。

## 8. 失败回滚条件与回滚方式

- 若加密库在真实 file:// 端到端失败且无法在本版本内修复：不发布 v1.16，保留 v1.15.0 工作文件与版本副本，报告阻塞；不把失败版本标记为成功。
- 若补丁导致默认流程回归且无法快速修复：用 `pdf-watermark-tool_v1.15.0.html` 覆盖工作主文件回滚；v1.16 版本目录若已 record 则保持不可变，另起补丁版本修正，不覆盖历史。
- 回滚不删除任何历史版本、用户文件或 Windows 备份。

## 9. 版本号与归档

- 语义化版本：新增向后兼容功能 → MINOR `v1.16.0`。
- 手动运行追加到 `run-log.json.manual_runs`，**不**追加 `runs`、**不**改 `completed_triggers=7`；`schedule-plan.json` 更新 current/latest/last_manual_*，保留 last_scheduled_* 与 completed_triggers。
