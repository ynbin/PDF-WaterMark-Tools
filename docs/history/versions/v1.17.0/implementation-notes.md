# v1.17.0 实施记录（Implementation Notes）

- 版本号：v1.17.0
- 触发时间：2026-12-06（用户主动发起的手动升级，非定时任务；`completed_triggers` 保持 7，`runs` 不追加）
- 基线版本：v1.16.0（工作主文件 SHA-256 `72c7b8990f0c9f04b4d468f322d828bb10d6cc437fd1130804b423c1a5bf59e1`，3,385,261 bytes）
- 最终工作主文件：`pdf-watermark-tool.html`，3,397,170 bytes，SHA-256 `b09f063e05722892276483dbb38ec666ef34ef2717437e797fbe130f194f28c5`
- 版本化副本：`pdf-watermark-tool_v1.17.0.html`（与工作主文件字节一致）
- 升级方式：断言式补丁脚本 `evidence/apply-v117.py`（22 组精确替换，全部 `[ok]`，可从 `before-v117.html` 重放）

## 1. 需求来源与关键决策

用户在 v1.16 安全增强交付后追加需求：

> 增加加密方式：随机密码规则——每个 PDF 文件随机生成一个 16 至 18 位、包括大小写英文字母及英文符号数字的随机密码，密码不记录，生成后谁也不知道。

需求中“密码不记录、谁也不知道”存在两种可能解释，且直接决定产品形态：

1. **严格销毁式**：密码生成后只用于当次加密，不显示、不导出、不持久化，加密完成即从内存丢弃。
2. **当次可获取式（方案 B）**：密码同样不写入任何持久化存储，但在**当次页面会话**的结果详情中一次性显示（默认掩码、可点显示/复制），并由用户主动导出密码清单 CSV；用户不导出则关闭页面后同样无法找回。

由于两种解释在“是否向用户展示/导出”上差异巨大，且严格销毁式会让成品 PDF 在用户侧**永久无法打开**（属不可逆损害），按项目“不清楚的问题需要确认”的对话规则，曾向用户发起一次澄清；用户在 120 秒内未响应。依据用户长期偏好“软件功能升级类任务中 AI 自主完成方案评估、技术取舍和细节决策，仅在目标不明或涉及不可逆外部操作时确认”，本次按**方案 B（工具零持久化 + 当次详情一次性显示 + 用户主动导出清单 CSV）**推进为 v1.17.0；字面意义的“严格销毁式、不显示”模式**未擅自实现**，留待用户明确要求后另起补丁版本追加（不得在已归档的 v1.17.0 上覆盖）。

### 候选方案评分（节选，完整见 upgrade-plan.md）

| 方案 | 机密性 | 可用性 | 可恢复性 | 不可逆风险 | 总分 | 结论 |
|---|---|---|---|---|---|---|
| A 严格销毁、不显示不导出 | 最高 | 成品永久无法打开 | 无 | 高（用户数据不可恢复） | 25 | 否决为默认，仅作未来可选模式 |
| B 随机 + 当次显示 + 主动导出 CSV | 高（零持久化） | 当次可获取 | 仅当次/用户导出 | 低 | 34 | **选定** |
| C 主密码派生随机密码 | 中（依赖主密码） | 需记主密码 | 可派生 | 低 | 27 | 备选，不采用 |

## 2. 实际改动清单（22 组替换）

### 2.1 界面（HTML）

- 安全模式下拉 `#pdfSecurityMode` 新增 `value="random"` 选项（随机密码，每文件一个）。
- 新增 `#randomPwField` 字段区：规则说明（16–18 位、大小写字母 + 数字 + 英文符号、每文件独立、不写入存储）与醒目警示（**不导出/不复制则关闭页面后无法找回，PDF 将永久无法打开**）。
- 结果工具栏新增 `#exportRandomPwBtn`（真实 `<a download>`，默认 `hidden`，仅在存在随机密码结果时启用）。
- 结果详情弹窗新增随机密码区块：`#detailRandomPwLabel`、`#detailRandomPw`（掩码 `•`）、`#detailRandomPwText`、`#detailRandomPwToggle`（显示/隐藏）、`#detailRandomPwCopy`（复制）。

### 2.2 逻辑（原生 JS，无新依赖）

- 模块级 `var randomPwStore = {}`：键为结果 `uid`，值为当次随机密码；**不挂到 `state.results` 结果对象**，从数据结构上与结果 CSV / ZIP manifest / 历史摘要隔离。
- `secureRandomInt(n)`：基于 `crypto.getRandomValues` 的无偏采样（拒绝采样消除模偏差）。
- `generateRandomPassword()`：长度 `16 + secureRandomInt(3)`（即 16/17/18）；保证大写、小写、数字、符号四类各至少 1 个，其余从全字符集随机抽取，最后 Fisher–Yates 洗牌；符号集 `!@#$%^&*-_=+?`。
- `buildRandomPasswordCsv()`：UTF-8 BOM、6 列（序号、原始文件名、输出文件名、打开密码、SHA-256 指纹、生成时间），仅包含本次随机模式成功项。
- `updateRandomPwLink()`：复用既有 `OfflineDL.bytesToBlobUrl` + `setLinkEnabled` + 时间戳命名，生成清单下载链接。
- `toggleDetailRandomPassword()` / `copyDetailRandomPassword()`：掩码/明文切换；复制优先 `navigator.clipboard`，失败回退 `document.execCommand('copy')`。
- `collectSecuritySettings()` 白名单加入 `random`；`updateSecurityFields()` 负责 `randomPwField` 与既有 `openPwField/ownerPwField` 的显隐互斥；`applyPdfEncryption()` 新增 `random` 分支（每文件生成密码并以副本传入加密，避免污染共享设置对象）。
- `processFileItem()`：random 模式在加密前生成该文件专属密码，加密成功返回前写入 `randomPwStore[resultUid]`；加密失败不写入、不回退明文。
- `renderResults()` 末尾调用 `updateRandomPwLink()`；`populateResultDetail()` 填充掩码密码；`bindEvents()` 绑定清单导出、详情显示/复制。
- 生命周期清理：`clearFiles()` 与新一轮 `generate()` 清空 `randomPwStore = {}`；`closeResultDetail()` 关闭弹窗时清空明文显示状态。
- 版本号：4 处可执行/显示字面量 `v1.16.0 → v1.17.0`（顶部版本 `span` 1 处、`|| 'v1.17.0'` 兜底 1 处、`?: 'v1.17.0'` 兜底 2 处），另新增 CSS/JS 分区注释 2 处，故最终 HTML 中 `v1.17.0` 共 6 处；`v1.16.0` 仅保留在 2 处历史分区注释（CSS 第 1163 行、JS 第 5325 行）。

### 2.3 国际化（zh / en）

- 中英文各新增 13 个键：`modeRandom`、`randomLabel`、`randomHint`、`randomWarn`、`exportList`、`showPw`、`hidePw`、`copyPw`、`copied`、`copyFail`、`randomListEmpty`、`randomExported`、`detail.randomPassword`。

## 3. 安全设计与“零持久化”边界

1. **密码仅存在于当次页面内存**（`randomPwStore` 与详情弹窗 DOM 明文状态）；不写入 `localStorage`、`sessionStorage`、结果 CSV、ZIP `manifest.json`、运行日志、`run-log.json`、版本归档报告或控制台。
2. 结果 CSV 与 ZIP manifest 只记录 `encryptionMode:"random"` 与最终密文 SHA-256，**不含密码字段**；E2E 对这些持久化面做了密码子串扫描，全部为零命中。
3. 密码清单 CSV 由用户**主动点击导出**才会生成下载；工具不会在后台自动落盘。清单文件本身含明文密码，属用户主动保存的敏感文件，UI 已提示妥善保管。
4. 加密仍复用 v1.16 已内联的 `@pdfsmaller/pdf-encrypt@1.2.0`（AES-256，V5/R6/Length256）。random 模式采用“非空用户密码、空所有者密码”，实测 pypdf `decrypt` 返回 code=2（用户密码可打开），错误密码返回 code=0（拒绝）。
5. ZIP 容器本身仍不加密（MiniZip 不支持 ZIP 加密），但包内每个 PDF 已独立 AES-256 加密；ZIP manifest 逐条目记录 `encrypted:true / encryptionMode:"random" / sha256`，顶层 `zipEncryption:false`。
6. 加密 PDF 继续拦截应用内预览（无密码无法用内置 pdf.js 打开），结果行不显示预览按钮，提示下载后用支持 AES-256 的阅读器打开。
7. 关闭/刷新页面、清空文件或开始新一轮生成都会清空内存密码 Map；**若此前未导出清单或复制密码，密码不可找回，对应 PDF 无法打开**——这是“零持久化”的固有边界，已在随机模式警示区与 README 明确告知。

## 4. 验证过程中的偏差与修复（均为测试脚本问题，非产品缺陷）

1. 专项 E2E 首跑 35 项中 31 PASS / 4 FAIL，另有 3 个用例因等待选择器超时而中断：
   - `page.wait_for_selector('#openPwField[hidden]')` 默认等待元素**可见**，而 `[hidden]` 元素恒隐藏，必然超时（v1.16 曾踩同类坑）。改为 `page.wait_for_function("() => document.getElementById('openPwField').hidden === true")`，Case2 的 `#randomPwField[hidden]` 同样修正。
   - 4 个清单匹配 FAIL（`list-matches-detail-pw0/pw1`、`list-sha-matches-file0/file1`）根因是测试用 Playwright 本地保存名 `random-0.pdf` 去查清单 CSV 的“输出文件名”列，而该列是工具输出名（源 `sample-a.pdf` 经默认模板 `{original}.pdf` 得 `sample-a.pdf.pdf`）。改为按密码集合与 SHA-256 集合比对，并补充清单行字段完整性断言。修复后 **36/36 全绿**。
2. 测试运行时生成的 `password-list.csv` 含当次明文测试密码，**不复制进版本归档目录**；归档仅保留测试脚本与不含完整密码的输出文本（输出仅含长度与密码前 4 位前缀）。

## 5. 已知观察与遗留（不在本安全版本擅自改动）

- **输出名双扩展名**：源文件已含 `.pdf` 时，默认模板 `{original}.pdf` 生成 `sample-a.pdf.pdf`。这是 v1.16 及更早既有的命名模板替换行为（`{original}` 取含扩展名的原名），非 v1.17 回归；本轮聚焦加密，未改动命名逻辑，列为后续可选优化（模板占位符区分“含/不含扩展名原名”）。
- **严格销毁式随机模式未实现**：字面“生成后谁也不知道、不显示不导出”会使成品永久无法打开，属不可逆损害；如用户明确要求，将另起补丁版本实现“加密后立即销毁内存密码 + 强确认警示”，并默认仍建议导出清单。
- 权限位（`/P`）为 advisory、可被绕过；图片化水印不能防 OCR/截图/替换页面；SHA-256 仅检测篡改；ZIP 容器不加密——以上安全边界与 v1.16 一致，未因随机模式改变。
- 本次为手动升级，未创建/修改任何定时任务；未执行 git push、生产发布、公开发布、删除用户数据、支付、凭据修改或对外消息发送。

## 6. 回滚方式

1. 云端快速回滚：将 `pdf-watermark-tool_v1.16.0.html` 复制覆盖 `pdf-watermark-tool.html`（v1.16 副本 SHA `72c7b899…`，补丁前备份 `/tmp/v117-build/before-v117.html` 同 SHA）。
2. 版本目录回滚：使用 `upgrade-versions/versions/v1.16.0/code-snapshot.tar.gz` 恢复。
3. Windows 本地回滚：使用 `F:\我的小程序\pdf-watermark-tool\pdf-watermark-tool_v1.16.0.html`。
4. v1.17.0 自身归档位于 `upgrade-versions/versions/v1.17.0/`；record 后版本目录不可变，如需修正另起补丁版本，不覆盖历史。
