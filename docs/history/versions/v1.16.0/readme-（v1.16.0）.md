# readme-（v1.16.0）

- 版本号：v1.16.0
- 触发日期：2026-12-06
- 触发方式：用户主动发起的**手动安全升级**（非定时任务触发；计划内 7 次定时触发已在 v1.15.0 收官，`completed_triggers` 保持 7，本次不计入）
- 版本主题：PDF 加密与完整性指纹安全增强包
- 基线版本：v1.15.0
- 最终 HTML：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool_v1.16.0.html`
- 工作主文件：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 版本目录：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.16.0/`
- HTML SHA-256：`72c7b8990f0c9f04b4d468f322d828bb10d6cc437fd1130804b423c1a5bf59e1`
- HTML 大小：3,385,261 bytes

## 1. 版本主题与问题诊断

2026-12-06 用户反馈“今天测试 v1.15 时发现 PDF 未加密、可以任意更改编辑 PDF 文字”。本次先对 v1.5.0 至 v1.15.0 共 11 个历史版本做全量核查，结论如下：

1. **“未加密”不是 v1.15 回归，而是自 v1.5 起从未实现 PDF 写入加密。** 11 个版本的 `canvasesToPdf` 实现规范化后哈希完全一致，均为“pdf.js 渲染 Canvas → JPEG → pdf-lib 嵌入图片 → `doc.save()`”，从未调用加密 API；pdf-lib 的 `save()` 也不支持密码参数。
2. v1.15 实际产物经 `pdfinfo`、pypdf、pikepdf 检查为**图片型 PDF**（单页 JPEG、无文本操作符、`pdftotext` 仅换页符），本身没有可直接编辑的文本层；编辑器里“可任意改文字”通常来自 OCR 重排、在图片上叠加文本/替换页面，或测试时打开了原始输入 PDF。
3. 经方案评估与用户“同意”，本次在不替换现有 pdf-lib 的前提下，新增**可选 AES-256 打开密码、可选权限声明（所有者密码 + `/P` 位）、最终 PDF 的 SHA-256 完整性指纹/篡改检测**，并修正安全说明与真实验证。

## 2. 三种加密模式

在输出区新增“PDF 加密与完整性”卡片，默认“不加密”以保持 v1.15 行为，用户可主动选择：

| 模式 | 打开密码 | 所有者密码 | 效果 |
|---|---|---|---|
| 不加密（默认） | 无 | 无 | 与 v1.15 一致的图片型水印 PDF，向后兼容 |
| AES-256 打开密码（推荐） | 必填 | 可选 | 真正的内容加密（V5/R6/AES-256），打开需密码；可同时设置所有者密码与权限 |
| 仅权限声明 | 无（空用户密码） | 必填 | 打开时不提示密码，但按 `/P` 位声明打印/复制/修改/批注/表单/组装权限 |

- 密码规则：6–128 个字符，AES-256 下 UTF-8 不超过 127 字节；打开密码与确认、所有者密码与确认必须一致；错误直接显示在字段下方并禁用“开始生成”。
- 权限复选：打印默认允许；复制内容、修改文档、添加批注、填写表单、组装文档默认关闭，可按需勾选。
- 密码**只存在于当次生成的内存**中，不写入 localStorage、CSV、ZIP manifest、运行日志、历史记录、控制台或结果对象；批量处理共用同一密码。
- 加密在浏览器本地完成（内联 `@pdfsmaller/pdf-encrypt@1.2.0`，MIT，Web Crypto），运行时零网络请求。

## 3. 完整性指纹与可追溯性

- 每个最终 PDF（加密模式下为**最终密文字节**）在生成后计算 SHA-256，写入：
  1. 结果详情弹窗“SHA-256 指纹”；
  2. 结果 CSV 新增“加密状态 / 加密算法 / SHA-256 指纹”三列；
  3. 全部 ZIP 与选中 ZIP 的 `manifest.json` 逐条目记录 `encrypted / encryptionMode / encryptionAlgorithm / sha256`，顶层记录 `zipEncryption:false`。
- 三处指纹与实际下载文件字节一致，可用于核对文件是否被篡改或替换。SHA-256 用于**检测**篡改，不能阻止修改。
- 加密失败时该文件进入失败结果行，**不会回退输出未加密 PDF 冒充成功**。

## 4. 加密 PDF 的使用与预览

- 加密 PDF 无法用本工具内置的 pdf.js 应用内预览器在无密码状态下打开；结果行不再显示“预览 / 应用内预览”按钮，界面提示下载后用支持 AES-256 的阅读器（如 Adobe Acrobat、WPS、Foxit、新版 Chrome/Edge 等）打开。
- 下载、系统分享与打包 ZIP 不受影响；ZIP 容器本身不加密（MiniZip 不支持 ZIP 加密），但包内每个 PDF 已独立加密。
- 忘记打开密码无法恢复 PDF 内容，请妥善保管密码。

## 5. 验证命令与真实结果

### 5.1 静态检查

- 14 个内联 `<script>` 块（含新增加密库 UMD 块）逐块 `node --check` 全部通过，`node_check_fail=0`。
- 真实外部 script/link 标签为 0，favicon 为内联 data URI，外部 CSS `url(http(s)://)` 为 0；UMD 头部注释中的示例 `<script src>` 不是真实标签。
- `v1.15.0` 残留 0 处，`v1.16.0` 出现 6 处。

### 5.2 专项端到端（34/34 通过）

`python3 e2e-v116.py`：默认不加密回归、AES-256 正确/错误密码、V5/R6/256、权限声明 `/P` 位、短密码/不一致校验、SHA-256 在详情/CSV/ZIP manifest 三处一致、加密项预览拦截、密码不落盘、零外部请求、无 pageerror。

### 5.3 边界与负向（4/4 通过）

`python3 e2e-v116-edge.py`：超长 UTF-8 密码（128 汉字/384 字节）被拦截；注入加密库异常时零明文下载、失败行与状态正确、无未捕获 pageerror。

### 5.4 v1.15 回归冒烟（通过）

`python3 regression-smoke_test.py` 输出 `SMOKE_TEST_PASSED`：导入预检、批量生成、结果筛选搜索、偏好持久化、快捷键、移动端布局、协作式取消等既有主流程在默认模式下未被破坏。

### 5.5 选型前置实测

Node 往返（user+owner、permissions-only、user-only 三类产物经 pypdf/pikepdf 验证）与浏览器 file:// 最小实测（`crypto.subtle` 可用、AES-256 与权限位正确、无 pageerror）均通过，证据见版本目录 `evidence/`。

## 6. 归档文件

版本目录 `upgrade-versions/versions/v1.16.0/`：

```text
├── upgrade-plan.md            # 诊断、候选评分、范围、验收、回滚、测试计划
├── implementation-notes.md     # 实际改动、关键决策、偏差修复、遗留
├── verification-report.md     # 静态检查、E2E、回归、归档与备份说明
├── manifest.json              # 版本元数据、测试与变更文件
├── readme-（v1.16.0）.md       # 本 README 的版本目录副本
├── e2e-v116.py / e2e-output.txt
├── e2e-v116-edge.py / edge-output.txt
├── regression-smoke_test.py / regression-output.txt
├── static-check-output.txt
├── evidence/                  # 加密库选型与浏览器实测脚本
└── code-snapshot.tar.gz
```

项目根目录同时保存 `pdf-watermark-tool_v1.16.0.html` 与本 `readme-（v1.16.0）.md`。

## 7. Windows 本地备份

- 环境：`MYREMOTEPC`，Windows PowerShell 7.6.4；目标目录 `F:\我的小程序\pdf-watermark-tool`。
- 归档完成后将版本化 HTML、本 README 与 `v1.16.0-reports/` 子目录下载到 F 盘，并用 `Get-FileHash -Algorithm SHA256` 与云端逐项比对。
- 最终本地路径、字节数与 SHA-256 以 `upgrade-versions/run-log.json` 中 v1.16.0 手动运行记录的 `local_backup` 对象为准；若文档在首次下载后更新导致哈希变化，按冲突保护规则保留旧副本并将最终文件另存为 `_retry` 后缀，不覆盖旧文件。
- 备份为副本，不替代云端版本目录与 `code-snapshot.tar.gz`，不覆盖或删除 F 盘既有版本。

## 8. 回滚方式

1. 云端快速回滚：将 `pdf-watermark-tool_v1.15.0.html` 复制覆盖 `pdf-watermark-tool.html`。
2. 版本目录回滚：使用 `upgrade-versions/versions/v1.15.0/code-snapshot.tar.gz` 恢复。
3. Windows 本地回滚：使用 `F:\我的小程序\pdf-watermark-tool\pdf-watermark-tool_v1.15.0.html`。
4. v1.16.0 自身归档位于 `upgrade-versions/versions/v1.16.0/`；如需撤销，不删除历史版本，只需把工作主文件切回 v1.15.0。若 v1.16 已 record，版本目录保持不可变，修正另起补丁版本。

## 9. 已知限制与离线安全确认

- 权限声明（`/P`）主要靠阅读器自觉执行，可被绕过；真正内容机密性由 AES-256 打开密码保证。
- 图片化 + 水印只能阻止普通文本选择，不能阻止 OCR、截图、图像编辑或替换页面；SHA-256 仅检测篡改，不阻止修改。
- ZIP 容器本身不加密；密码不保存、不找回。
- 单文件 HTML，原生 JS，CSS/JS/图标/加密库全部内联，支持 `file://` 双击打开，默认零外部网络依赖；文件不上传，加密与指纹均在浏览器本地完成。
- 本次为手动升级，未创建或修改任何定时任务；未执行 git push、生产发布、公开发布、删除用户数据、支付、凭据修改或对外消息发送。
