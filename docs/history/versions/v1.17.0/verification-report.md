# v1.17.0 验证报告（Verification Report）

- 版本：v1.17.0（手动升级，非定时触发；`completed_triggers` 保持 7）
- 基线：v1.16.0（SHA-256 `72c7b8990f0c9f04b4d468f322d828bb10d6cc437fd1130804b423c1a5bf59e1`）
- 被测产物：`pdf-watermark-tool.html`（3,397,170 bytes，SHA-256 `b09f063e05722892276483dbb38ec666ef34ef2717437e797fbe130f194f28c5`），版本化副本 `pdf-watermark-tool_v1.17.0.html` 字节一致
- 验证时间：2026-12-06（Asia/Shanghai）
- 结论：**PASS**（专项 36/36、v1.16 回归 34/34、边界负向 4/4、冒烟通过、静态检查 14/14）

> 本报告不记录任何真实随机密码。专项 E2E 运行时随机生成的密码仅存在于当次浏览器内存与当次下载的测试清单中；含明文测试密码的 `password-list.csv` 与加密样本 PDF 不纳入版本归档，归档的 `e2e-output.txt` 仅含长度与密码前 4 位前缀。

## 1. 测试环境

| 组件 | 版本 / 路径 |
|---|---|
| 操作系统 | Linux（云主机 vm） |
| Node.js | v22.23.4（`node --check` 语法检查） |
| Python | 3.12.11 |
| 浏览器自动化 | Playwright Python + Chromium `/usr/local/bin/chromium`（headless，`--no-sandbox`） |
| PDF 校验 | pypdf 5.9.0、pikepdf 10.5.1（加密字典 V/R/L、解密往返） |
| 样本生成 | reportlab 4.4.1（自建 `sample-a.pdf` / `sample-b.pdf`） |
| 被测页面 | `file://` 直接打开离线单文件 HTML，零外部请求 |

## 2. 静态检查（PASS）

命令：对 HTML 内全部内联 `<script>` 块逐块提取后 `node --check`，并统计真实外部引用与版本字面量。完整输出见 `static-check-output.txt`。

- 内联 script 块：**14 个，`node_check_fail=0`**（含内联加密库 UMD 块）。
- 真实外部 `<script src>` / 外部 HTTP `<link>`：**0**；favicon 为内联 data URI。
- 版本字面量：`v1.17.0` 出现 6 处（顶部显示 1、运行版本兜底 3、新增分区注释 2）；`v1.16.0` 残留 2 处，均为历史分区注释（CSS/JS），非运行版本号。
- 运行时零外部请求另由 E2E 用例 `no-external-request` 佐证（`ext=[]`）。

## 3. v1.17.0 专项端到端（36/36 PASS）

脚本：`e2e-v117-random.py`（双文件 `sample-a.pdf` / `sample-b.pdf`，选择“随机密码”模式，真实点击生成、下载、解密回读、导出清单）。完整输出见 `e2e-output.txt`。

### 3.1 界面与交互（7 项）

- `random-ui-fields`：选择 random 后 `#randomPwField` 显示、`#openPwField` 隐藏，警示区可见。
- `random-run-enabled-without-manual-pw`：随机模式无需手填密码，“开始生成”按钮可点（无校验错误阻断）。
- `random-two-success-rows`：两个文件均生成成功结果行。
- `random-export-btn-visible`：存在随机密码结果时，工具栏“导出密码清单”按钮显示。
- `empty-export-btn-hidden`：无随机结果时导出按钮保持隐藏。
- `switch-back-none-hides-random`：切回“不加密”后随机字段与导出按钮隐藏。
- `case2-no-pageerror`：模式切换全过程无未捕获 pageerror。

### 3.2 密码生成规则（5 项）

- `pw0-format len=18`、`pw1-format len=17`：长度落在 16–18 位区间（本次分别为 18、17）。
- `pw0-four-classes`、`pw1-four-classes`：每个密码同时包含大写字母、小写字母、数字、英文符号四类字符。
- `pw-distinct-per-file`：两个文件密码互不相同（每文件独立随机）。

### 3.3 加密强度与正确性（8 项）

- `pdf0-encrypted` / `pdf1-encrypted`：下载产物为加密 PDF（pypdf `is_encrypted=True`）。
- `pdf0-correct-password code=2` / `pdf1-correct-password code=2`：用清单密码可成功解密（pypdf 返回 2，用户密码级别）。
- `pdf0-wrong-password-rejected code=0` / `pdf1-wrong-password-rejected code=0`：错误密码被拒绝（返回 0）。
- `pdf0-aes256-v5r6 V=5 R=6 L=256` / `pdf1-aes256-v5r6 V=5 R=6 L=256`：加密字典为 AES-256（V5 / R6 / Length 256）。

### 3.4 密码清单 CSV 与一致性（5 项）

- `list-csv-header`：表头为 `序号,原始文件名,输出文件名,打开密码,SHA-256指纹,生成时间`（UTF-8 BOM，6 列）。
- `list-csv-two-rows`：双文件对应 2 行数据。
- `list-matches-detail-pw0` / `list-matches-detail-pw1`：清单密码与结果详情弹窗当次显示的密码一致（集合比对）。
- `list-sha-matches-file0` / `list-sha-matches-file1`：清单 SHA-256 与实际下载 PDF 字节的 `sha256sum` 一致。
- `list-row-fields-nonempty`：每行原始名、输出名、合规密码、64 位 SHA 均非空。

### 3.5 零持久化与泄漏面（7 项）

- `localstorage-no-pw0`：`localStorage` 全量扫描无任何随机密码子串。
- `result-csv-no-passwords`：结果 CSV 不含密码列/密码值，仅含加密状态标签。
- `zip-manifest-no-passwords`：ZIP `manifest.json` 不含密码字段。
- `zip-manifest-random-meta`：manifest 逐条目记录 `encrypted:true`、`encryptionMode:"random"` 与最终密文 SHA-256。
- `zip-container-not-encrypted`：ZIP 容器本身未加密（顶层 `zipEncryption=false`），包内 PDF 独立加密。
- `no-preview-buttons`：加密结果行不显示应用内预览按钮。
- `no-external-request`：全程无外部网络请求；`no-pageerror`：无未捕获异常。

> 说明：首跑曾出现 4 个清单匹配 FAIL 与 3 个等待超时，均定位为**测试脚本自身问题**（`wait_for_selector('[hidden]')` 等待可见元素；用 Playwright 本地保存名匹配清单输出名），修正等待方式与集合比对后 36/36 全绿；产品代码无需返工。详见 `implementation-notes.md` 第 4 节。

## 4. 回归测试

### 4.1 v1.16 主 E2E（34/34 PASS）

脚本：`regression/e2e-v116.py`，输出 `regression/v116-output.txt`。覆盖默认不加密、AES-256 打开密码正确/错误、V5/R6/256、所有者密码与 `/P` 权限位（复制/修改/批注/表单/组装拒绝、打印允许）、短密码与两次不一致校验、SHA-256 在详情/结果 CSV/ZIP manifest 三处一致、加密项预览拦截、密码不落 localStorage、零外部请求、无 pageerror。v1.17 在保留全部 v1.16 模式与行为的前提下通过，向后兼容。

### 4.2 边界与负向（4/4 PASS）

脚本：`regression/e2e-v116-edge.py`，输出 `regression/edge-output.txt`。

- `utf8-overlong-blocked`：128 个汉字（384 字节）密码被“AES-256 最多 127 个 UTF-8 字节”拦截并禁用生成。
- `encrypt-failure-no-plaintext-download`：注入加密库异常时零明文下载链接。
- `encrypt-failure-status-shown`：失败行与“成功 0 个，失败 1 个”状态正确。
- `encrypt-failure-no-uncaught-pageerror`：无未捕获 pageerror。

### 4.3 v1.15 回归冒烟（PASS）

脚本：`regression/regression-smoke_test.py`（版本断言已更新为 v1.17.0），输出 `regression/smoke-output.txt`，末行 `SMOKE_TEST_PASSED`。覆盖导入预检、批量生成、结果筛选搜索、偏好持久化、快捷键、移动端布局、协作式取消等既有主流程，默认模式未被破坏。

## 5. 密码零持久化核查方法

1. 运行前清空浏览器上下文 `localStorage/sessionStorage`；生成后遍历 `localStorage` 全部键值，断言不含任一当次密码（`localstorage-no-pw0`）。
2. 解析下载的结果 CSV 与 ZIP 内 `manifest.json`，断言无密码字段且不含密码子串（`result-csv-no-passwords`、`zip-manifest-no-passwords`）。
3. 检查 `state.results` 结果对象不含密码字段（密码仅存于模块级 `randomPwStore` Map，键为 uid）；`randomPwStore` 在清空文件与新一轮生成时重置。
4. 归档目录只保留测试脚本与脱敏输出；含明文测试密码的 `password-list.csv`、加密样本 PDF 不归档。
5. 版本归档报告、`run-log.json`、`schedule-plan.json`、CHANGELOG 与 README 均不写入任何真实随机密码。

## 6. 归档与 Windows 本地备份

- 云端版本目录：`upgrade-versions/versions/v1.17.0/`（`upgrade-plan.md`、`implementation-notes.md`、本报告、`manifest.json`、全角 README、测试脚本与输出、`evidence/`、`code-snapshot.tar.gz`）。
- 项目根双写：`pdf-watermark-tool_v1.17.0.html` 与 `readme-（v1.17.0）.md`。
- Windows 备份：归档后切换 `MYREMOTEPC`（Windows PowerShell 7.6.4），将版本化 HTML、全角 README 与 `v1.17.0-reports/`（含 `evidence/`）下载到 `F:\我的小程序\pdf-watermark-tool\`，用 `Get-FileHash -Algorithm SHA256` 与云端 `sha256sum` 逐项比对；最终文件清单、字节数与 SHA-256 以 `upgrade-versions/run-log.json` 中 v1.17.0 手动运行记录的 `local_backup` 对象为准。
- 备份为副本，不替代云端版本目录与 `code-snapshot.tar.gz`，不覆盖或删除 F 盘既有版本。

## 7. 已知边界（与实现一致）

- 随机密码仅存当次页面内存；若未主动导出清单或复制密码即关闭/刷新页面，密码不可找回，对应 PDF 无法打开（UI 已强警示）。
- ZIP 容器本身不加密；包内 PDF 已独立 AES-256。权限位 `/P` 为 advisory；图片化水印不能防 OCR/截图/替换页面；SHA-256 仅检测篡改。
- 字面“严格销毁式、不显示不导出”模式本次未实现（会导致成品永久无法打开）；如用户明确要求，另起补丁版本追加。

## 8. 结论

v1.17.0 在不破坏 v1.16 既有加密与全部主流程的前提下，新增“每文件随机密码（16–18 位、四类字符、AES-256、零持久化、当次显示 + 主动导出清单）”模式；专项、回归、边界、冒烟与静态检查全部通过，密码不落盘核查通过，满足手动升级验收标准，准予归档与备份。
