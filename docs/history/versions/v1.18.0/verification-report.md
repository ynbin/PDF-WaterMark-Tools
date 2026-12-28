# v1.18.0 验证报告（Verification Report）

- 版本：v1.18.0（手动升级，非定时触发；`completed_triggers` 保持 7，`runs` 不追加）
- 基线：v1.17.0（SHA-256 `b09f063e05722892276483dbb38ec666ef34ef2717437e797fbe130f194f28c5`）
- 被测产物：`pdf-watermark-tool.html`（3,402,623 bytes，SHA-256 `4560c9aecdfa4dcf3cbd1edfc4c2ec5509aa12b72ca35a11635591345c5558f7`），版本化副本 `pdf-watermark-tool_v1.18.0.html` 字节一致
- 验证时间：2026-12-06（Asia/Shanghai）
- 结论：**PASS**（v1.18 专项 37+17+21=75/75；回归 v1.17 36/36、v1.16 34/34、边界 4/4；冒烟通过；静态检查 14/14）

> 本报告不记录任何真实随机密码或 owner 密码。专项 E2E 中 open/permissions 模式使用固定测试夹具密码（仅脚本内，不写入归档报告）；random 模式密码由浏览器当次生成，输出仅记录长度与权限码，不含密码明文。含明文测试密码的清单 CSV 与加密样本 PDF 不纳入版本归档。

## 1. 测试环境

| 组件 | 版本 / 路径 |
|---|---|
| 操作系统 | Linux（云主机 vm） |
| Node.js | v22.23.4（`node --check` 语法检查） |
| Python | 3.12.11 |
| 浏览器自动化 | Playwright Python + Chromium `/usr/local/bin/chromium`（headless，`--no-sandbox --disable-dev-shm-usage`） |
| PDF 校验 | pypdf 5.9.0、pikepdf 10.5.1（加密字典 V/R/L、`/P` 位、`/O` `/U`、解密往返） |
| 样本生成 | reportlab 4.4.1（PDF）、Pillow 10.4.0（JPG/PNG） |
| 移动模拟 | Playwright context `viewport=390x844, is_mobile=True, has_touch=True, color_scheme=dark` |
| 被测页面 | `file://` 直接打开离线单文件 HTML，零外部请求 |

## 2. 静态检查（PASS）

命令：`python3 static-check.py`（HTMLParser 提取全部内联 `<script>` 块逐块 `node --check`，统计外部引用与 SHA）。完整输出见 `static-check-final.txt`。

- 内联 script 块：**14 个，`node_check_fail=0`**（含内联 pdf.js / pdf-lib / pdf-encrypt / XLSX / html2canvas / MiniZip 等 UMD 块）。
- 真实外部 `<script src>` / 外部 HTTP `<link>`：**0**；favicon 为内联 data URI。
- 版本字面量：`v1.18.0` 共 7 处（顶部显示 1、运行版本兜底 3、分区/注释等 3）；`v1.17.0` 残留 2 处，均为历史分区注释（CSS/JS），非运行版本号。
- 产物 SHA-256 `4560c9aecdfa4dcf3cbd1edfc4c2ec5509aa12b72ca35a11635591345c5558f7`，3,402,623 bytes。
- 运行时零外部请求另由各 E2E 用例 `no-external-request` 佐证（`ext=[]`）。

## 3. v1.18.0 专项端到端（75/75 PASS）

### 3.1 加密加固专项 `e2e-v118-security.py`（37/37 PASS）

脚本真实点击生成 3 个加密 PDF（open-password / random / permissions），用 pypdf + pikepdf 审计。完整输出见 `e2e-security-output.txt`。

**open-password 模式（15 项）**

- `open-encrypted`：产物 `is_encrypted=True`；`open-empty-pw-rejected`（空密码 `decrypt=0`）、`open-wrong-pw-rejected`（错误密码 `=0`）、`open-user-pw-ok code=1`（正确 user 密码可开）。
- `open-aes256-v5r6 V=5 R=6 L=256`：AES-256 加密字典正确。
- `open-owner-neq-user O=48B U=48B`：独立随机 owner 派生，`/O != /U`（owner 密码不记录）。
- 权限位（user 密码下 pikepdf `pdf.allow`）：`open-allow-print print_lowres=True`；`open-deny-modify modify_other=False`、`open-deny-extract extract=False`、`open-deny-annotate modify_annotation=False`、`open-deny-assemble modify_assembly=False`。
- UI：`open-mobile-hint-visible`（`#securityMobileHint` 可见）、`open-note-mentions-owner`（说明含“所有者”）；无 pageerror、零外部请求。

**random 模式（16 项）**

- `random-pw-format len=16`：当次随机密码长度落在 16–18 位区间（本次 16）。
- 加密强度与 open 一致：`random-encrypted`、空/错密码拒绝、`random-user-pw-ok code=1`、`random-aes256-v5r6 V=5 R=6 L=256`、`random-owner-neq-user`。
- 权限位：`random-allow-print` 与 `random-deny-modify/extract/annotate/assemble` 全部符合只读+打印策略。
- 零持久化：`random-csv-no-owner-column`（清单 CSV 表头为 `序号,原始文件名,输出文件名,打开密码,SHA-256指纹,生成时间`，**无 owner 列**）；`random-localstorage-no-pw`（localStorage 全量扫描无当次密码）；无 pageerror、零外部请求。

**permissions 高级模式回归（6 项）**

- `perm-options-field-visible`：权限区 `fieldHidden=False`、checkbox `display=block`、`box=13x13`（UI 正常）。
- 显式勾选“允许修改/允许复制/允许打印”后 `perm-modify-bit-set`、`perm-copy-bit-set`、`perm-print-bit-set` 均置 1（实测 `/P=0xfffffadc`，`0x8/0x10/0x4` 位为 1）。
- `perm-wrong-owner-rejected`（错误 owner 密码 `decrypt=0`）；`perm-no-pageerror`。

> 说明：首跑 2 个 FAIL 均为测试脚本问题——mobileHint 初始缺 `id`、permissions 用例误写 checkbox id（`permAllowModify` 应为 `permAllowModifying`）且 `page.check` 受自定义控件 actionability 影响；补 id、改用 JS 置位并派发 change 后 37/37 全绿，产品代码未因测试问题返工（mobileHint 的 id 属可测试性增强，已纳入补丁 P09 重放）。

### 3.2 移动浅色专项 `e2e-v118-theme.py`（17/17 PASS）

移动视口 390×844 + `is_mobile/touch` + 模拟系统深色（`color_scheme=dark`），完整输出见 `e2e-theme-output.txt`。

- `mobile-fresh-default-light`：全新无 localStorage 首屏 `data-theme=light`（旧版会跟随系统深色）；`mobile-color-scheme-light`（计算值 `color-scheme=light`）；`mobile-body-bg-light-or-transparent`（body 背景 `rgb(242,239,231)` 浅色）。
- `mobile-btn-visible-touch-size`：主题按钮可见且 `176×40`（满足移动触控，`min-width:120/min-height:40` 生效）。
- `mobile-toggle-dark-persist`：点击切深后 `data-theme=dark`、localStorage `dark`、`aria-pressed=true`，body 背景 `rgb(20,24,28)`；`mobile-dark-survives-reload`（reload 后保持）。
- `mobile-toggle-light-persist` / `mobile-light-survives-reload`：切回浅色并持久化；`mobile-clear-storage-default-light`：清除 localStorage 后 reload（仍模拟系统深色）回到默认 light。
- 桌面回归 `desktop-default-light`、`desktop-toggle-dark`、`desktop-dark-survives-reload`、`desktop-toggle-light` 全部通过（桌面按钮 `70×32`）；全程无 pageerror、零外部请求。

### 3.3 占位符专项 `e2e-v118-naming.py`（21/21 PASS）

上传 `sample-a.pdf`、`photo.jpg`、`pic.png`、`UPPER.PDF` 四样本，预览矩阵 + 3 次真实下载，完整输出见 `e2e-naming-output.txt`。

**预览矩阵（13 项）**

- 默认模板 `{original}.pdf`：输出集合恰为 `sample-a.pdf / photo.pdf / pic.pdf / UPPER.pdf`；`default-no-double-pdf`（无 `.pdf.pdf`）、`default-no-source-ext-leak`（无 `photo.jpg.pdf`/`pic.png.pdf`/`upper.pdf.pdf` 泄漏）。
- `{name}-watermarked.pdf`：`sample-a-watermarked.pdf`、`photo-watermarked.pdf` 等正确。
- `{index:03d}_{name}.pdf`：序号前缀恰为 `001/002/003/004`，去掉前缀后主名集合为 `UPPER.pdf/photo.pdf/pic.pdf/sample-a.pdf`（补零修复生效）。
- `{original}{ext}.pdf`：PDF 输入连续重复扩展名折叠（`sample-a.pdf`、`UPPER.pdf`，无 `.pdf.pdf`）；jpg/png 因模板显式含 `{ext}` 保留为 `photo.jpg.pdf`/`pic.png.pdf`（属显式模板语义，非默认路径）。
- 预览无 pageerror、零外部请求。

**真实下载端到端（8 项）**

- `download-default-sample-name`：`sample-a.pdf` 输入 + 默认模板，下载 `suggested_filename='sample-a.pdf'`（不再 `.pdf.pdf`），产物为有效 PDF。
- `download-jpg-to-pdf-name`：`photo.jpg` → `photo.pdf`，产物有效。
- `download-upper-normalized-name`：`UPPER.PDF` → `UPPER.pdf`（扩展名小写归一、主名大小写保留），产物有效；均无 pageerror。

## 4. 回归测试（74/74 + 冒烟 PASS）

### 4.1 v1.17 随机密码主 E2E（36/36 PASS）

脚本 `regression/e2e-v117-random.py`（OUT 已隔离到 `regression-out/v117`），输出 `regression-out/v117-output.txt`。覆盖双文件随机密码格式/四类字符/每文件不同、AES-256 V5/R6/256、正确/错误密码、清单 CSV 表头与行数、清单与详情密码一致、清单 SHA 与下载字节一致、localStorage/结果 CSV/ZIP manifest 零密码、manifest 随机元数据、ZIP 容器不加密、预览按钮隐藏、零外部请求、无 pageerror、切回不加密隐藏随机字段。v1.18 加密加固（open/random 权限与 owner 调整）未破坏 v1.17 随机模式。

### 4.2 v1.16 加密主 E2E（34/34 PASS）

脚本 `regression/e2e-v116.py`（OUT 隔离到 `regression-out/v116`），输出 `regression-out/v116-output.txt`。覆盖默认不加密、open AES-256 正确/错误、V5/R6/256、所有者密码与 `/P` 权限位（默认 permissions 模式 modify/copy/annotate/assembly 拒绝、print 允许，实测 `Permissions(... print_lowres=True, print_highres=True)`）、短密码/两次不一致校验、SHA-256 在详情/结果 CSV/ZIP manifest 三处一致、加密项预览拦截、密码不落 localStorage、零外部请求、无 pageerror。

### 4.3 边界与负向（4/4 PASS）

脚本 `regression/e2e-v116-edge.py`，输出 `regression-out/edge-output.txt`：`utf8-overlong-blocked`（超长 UTF-8 密码拦截）、`encrypt-failure-no-plaintext-download`（加密失败零明文下载）、`encrypt-failure-status-shown`（成功 0/失败 1 状态）、`encrypt-failure-no-uncaught-pageerror`。

### 4.4 回归冒烟（PASS）

脚本 `regression/regression-smoke_test.py`（版本断言已更新为 v1.18.0），输出 `regression-out/smoke-output.txt`，末行 `SMOKE_TEST_PASSED`。覆盖导入预检、批量生成、结果筛选搜索、偏好持久化、快捷键、移动端布局、协作式取消等既有主流程，默认模式未被破坏。

## 5. 密码零持久化与脱敏核查

1. open/random 模式的**独立随机 owner 密码**仅为 `applyPdfEncryption` 内局部变量，参与 `/O` 派生后即随调用栈释放；不写入 `randomPwStore`、结果对象、localStorage、结果 CSV、密码清单 CSV、ZIP manifest、run-log、版本报告或控制台。
2. random 模式的用户打开密码沿用 v1.17 设计：仅存模块级内存 Map（键为结果 uid），结果详情默认掩码、可主动导出 UTF-8 BOM 清单 CSV；E2E 断言清单 CSV 无 owner 列、localStorage 无密码子串。
3. 归档目录只保留测试脚本与脱敏输出（输出仅含长度、权限码、`/P` 十六进制与布尔权限）；含明文测试密码的 `password-list.csv`、加密样本 PDF（`e2e-security/*.pdf`、`e2e-naming/*.pdf`）不复制进版本归档。
4. 版本归档报告、`run-log.json`、`schedule-plan.json`、CHANGELOG 与 README 均不写入任何真实随机/owner 密码。

## 6. 归档与 Windows 本地备份

- 云端版本目录：`upgrade-versions/versions/v1.18.0/`（`upgrade-plan.md`、`implementation-notes.md`、本报告、`manifest.json`、全角 README、专项与回归测试脚本及输出、`evidence/`、`code-snapshot.tar.gz`）。
- 项目根双写：`pdf-watermark-tool_v1.18.0.html` 与 `readme-（v1.18.0）.md`。
- Windows 备份：归档后切换 `MYREMOTEPC`（Windows PowerShell 7.6.4），将版本化 HTML、全角 README 与 `v1.18.0-reports/`（含 `evidence/`、`e2e/`）下载到 `F:\我的小程序\pdf-watermark-tool\`，用 `Get-FileHash -Algorithm SHA256` 与云端 `sha256sum` 逐项比对；最终文件清单、字节数与 SHA-256 以 `upgrade-versions/run-log.json` 中 v1.18.0 手动运行记录的 `local_backup` 对象为准。
- 备份为副本，不替代云端版本目录与 `code-snapshot.tar.gz`，不覆盖或删除 F 盘既有版本。

## 7. 已知边界（与实现一致）

- `/P` 权限位为建议性（advisory），标准阅读器执行、忽略权限的编辑器可绕过；真正内容机密性由 AES-256 打开密码保证。持正确密码者仍可截图、打印为 PDF、提取页面图像或另存副本，离线工具无法阻止；水印已烧录页面像素。
- 手机端“完全免密打开”需真实设备/App 信息才能精准复现；本版以标准加密字典审计、权限加固与手机兼容指引覆盖。AES-256 需较新阅读器，微信/QQ 内置预览或老旧阅读器可能不支持/忽略权限。
- 手机浏览器强制深色属浏览器层，`color-scheme` 可缓解但不能保证所有国产内核一致。
- 加密库 `@pdfsmaller/pdf-encrypt@1.2.0` 后 4 个权限位映射与标准 PDF 位编号存在偏移、基础掩码强制 fill-forms/accessibility；图片型 PDF 无表单，实际风险低，列 v1.19 评估。
- ZIP 容器本身不加密；图片化水印不能防 OCR/截图/替换页面；SHA-256 仅检测篡改。
- bug4 代码深度重构拆至 v1.19.0，本版未做大规模重命名/拆分。

## 8. 结论

v1.18.0 在不破坏 v1.16/v1.17 既有加密与全部主流程的前提下，完成手机端加密只读加固（独立 owner + 收紧 `/P` + 手机兼容告知）、移动浅色模式修复（默认浅色 + `color-scheme` + 触控布局）与输出占位符优化（主名语义、`{index:03d}`、智能去重）；专项 75 项、回归 74 项、冒烟与静态检查全部通过，密码零持久化核查通过，满足手动升级验收标准，准予归档与备份。
