# readme-（v1.18.0）

- 版本号：v1.18.0
- 触发日期：2026-12-06
- 触发方式：用户主动发起的**手动升级**（非定时任务触发；计划内 7 次定时触发已在 v1.15.0 收官，`completed_triggers` 保持 7，本次不计入）
- 版本主题：手机端加密只读加固、移动浅色模式修复、输出文件名占位符优化
- 基线版本：v1.17.0
- 最终 HTML：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool_v1.18.0.html`
- 工作主文件：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 版本目录：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.18.0/`
- HTML SHA-256：`4560c9aecdfa4dcf3cbd1edfc4c2ec5509aa12b72ca35a11635591345c5558f7`
- HTML 大小：3,402,623 bytes

## 1. 需求来源与方案决策

用户在手机端实测 v1.17 后提出 4 项：

1. 【安全 bug】加密 PDF 在手机上仍可不输密码编辑，还能“另存为没有水印的文件”。
2. 【bug】浅色模式在手机上无效。
3. 【优化】输出文件名占位符优化（默认模板对已含 `.pdf` 的源文件产出 `xxx.pdf.pdf`）。
4. 【重构】按通用编写规范重新梳理源代码，让程序员能看懂。

曾就“手机端加密实际现象”与“重构节奏”发起澄清，用户 120 秒未响应。依据“软件升级类任务由 AI 自主完成方案评估、技术取舍与细节决策，仅目标不明或不可逆外部操作才确认”的偏好，本次采用**方案 A：v1.18.0 聚焦修复 3 个 bug 并加固加密；第 4 项代码深度重构拆到 v1.19.0 独立版本**（候选 B 同版深度重构回归风险高、候选 C 拆多文件工程改变 17 版离线单文件交付形态，均否决，详见 `upgrade-plan.md`）。

## 2. 本次修复总览

| 编号 | 问题 | 修复 |
|---|---|---|
| bug1 | open/随机加密持密码者即所有者、`/P` 全开，可编辑/另存 | open/random 统一“只读+打印”权限位 + 独立随机 owner（不保存）；新增手机兼容与权限局限说明 |
| bug2 | 手机浅色模式无效、系统深色/浏览器强制深色干扰 | 无保存偏好时默认浅色（不跟随系统）；声明 `color-scheme`；移动端主题按钮触控排布兜底 |
| bug3 | 默认模板产出 `.pdf.pdf`；`{index:03d}` 不生效；`{ext}` 语义不清 | `{original}` 改为主名、`{ext}` 含点；支持 `{index:03d}` 补零；末尾智能去重与扩展名归一 |
| 重构 | 源代码可读性 | 本版不做大规模重构，**拆至 v1.19.0**（业务分区/模块地图/JSDoc/统一命名） |

## 3. 加密加固说明（bug1）

### 3.1 四种加密模式（默认仍为“不加密”，向后兼容）

| 模式 | 打开密码 | 所有者密码 | v1.18 权限策略 |
|---|---|---|---|
| 不加密（默认） | 无 | 无 | 与 v1.15–v1.17 一致的图片型水印 PDF |
| AES-256 打开密码（v1.16） | 必填 | **v1.18 起随机生成、不保存** | 只读 + 打印；修改/复制/批注/提取/组装关闭 |
| 仅权限声明（v1.16） | 无（空用户密码） | 必填（用户自设） | 保持 v1.16 行为，按勾选的 `/P` 位声明 |
| 每文件随机密码（v1.17） | 每文件自动生成 | **v1.18 起随机生成、不保存** | 只读 + 打印；修改/复制/批注/提取/组装关闭 |

- **独立随机 owner**：open-password 与 random 模式在加密时为每个 PDF 随机生成 16–18 位所有者密码，仅作为本次加密调用的局部变量参与 `/O` 派生，**不写入内存 Map、清单 CSV、localStorage、ZIP manifest、日志或报告**；用打开密码（user）打开时，标准阅读器按 `/P` 限制操作，owner 无人知晓故无法在阅读器中解除限制。
- **权限位实测**：AES-256（V5/R6/Length256）；正确 user 密码可开、空/错误密码拒绝；user 密码下 `print_lowres=True`，`modify_other/extract/modify_annotation/modify_assembly=False`；permissions 高级模式显式勾选的位仍正确置 1（回归保护）。

### 3.2 手机端兼容与客观局限（请务必阅读）

- AES-256 需较新阅读器：推荐 **Adobe Acrobat、新版 WPS、Chrome/Edge**；**微信/QQ 内置预览或老旧手机阅读器可能不支持 AES-256 或忽略权限位**，请下载文件后用专业阅读器打开。
- **PDF 权限位（`/P`）是建议性的（advisory）**：尊重权限的标准阅读器会进入只读+打印；忽略权限的编辑器或专业工具仍可能修改。
- **离线工具无法阻止持正确密码者另存副本**：截图、打印为 PDF、提取页面图像、用忽略权限的编辑器“另存为”通常不受 `/P` 限制；水印已烧录在页面像素中，可阻止普通文本选择，但不能阻止 OCR、截图或图像编辑。本工具不具备在线 DRM。
- 若手机端出现“完全不弹密码即可打开”，最可能是内置预览/老旧阅读器对 AES-256 兼容不佳、解密失败后回退忽略加密，或测试的是 v1.15 及以前产物（加密功能自 v1.16 才引入，v1.5–v1.15 从未写入加密代码）。如提供具体 App 名称与现象，可在后续版本评估兼容模式（AES-128/RC4，需显著标注风险）。

## 4. 移动浅色模式修复（bug2）

- **默认浅色**：首次打开（无手动选择）固定浅色主题，不再跟随手机系统深色，避免首屏深色与“档案室浅色主视觉”不一致；手动切换后写入 localStorage 并优先记住。
- **`color-scheme` 声明**：`:root{color-scheme:light}`、深色主题 `color-scheme:dark`，缓解手机浏览器对表单控件、滚动条的强制反色。
- **移动按钮排布**：窄屏（≤859px）主题按钮 `flex:1 1 auto;min-width:120px`、触控高度 ≥40px，换行后不被压缩。
- **手机自测**：用手机浏览器打开 HTML → 顶部“深色模式/浅色模式”按钮可切换并在刷新后保持；若系统开启“强制深色/夜间模式”，个别国产内核仍可能在浏览器层反色，可在浏览器设置中关闭该网页的强制深色。

## 5. 输出文件名占位符优化（bug3）

### 5.1 占位符语义（v1.18 修正）

| 占位符 | 含义 | 示例（源 `sample-a.pdf`） |
|---|---|---|
| `{original}` | 原文件名**不含扩展名**（与 `{name}` 同义） | `sample-a` |
| `{name}` | 同名主名（不含扩展名） | `sample-a` |
| `{ext}` | 原扩展名**含点、小写** | `.pdf` / `.jpg` |
| `{date}` / `{time}` | 生成日期 / 时间 | `20261206` / `040000` |
| `{index}` | 序号（默认 3 位补零） | `001` |
| `{index:03d}` | 序号按指定宽度补零（1–12 位） | `001` / `0001` |
| `{wm}` | 水印文本清洗后片段 | （按水印内容） |

### 5.2 自动去重与扩展名归一

- 默认模板 `{original}.pdf`：`sample-a.pdf` → `sample-a.pdf`（**不再 `.pdf.pdf`**）；`photo.jpg` → `photo.pdf`；`pic.png` → `pic.pdf`；`UPPER.PDF` → `UPPER.pdf`（主名大小写保留，扩展名小写归一）。
- 已以 `.pdf` 结尾时折叠连续重复（`a.pdf.pdf` → `a.pdf`）；未以目标扩展名结尾时先去除末尾任意 1–10 位字母数字扩展名再补 `.pdf`/`.zip`；超长截断保留目标扩展名。
- 子目录路径自动保留；ZIP 命名模板不受 PDF 去重逻辑影响。
- 逐文件命名预览（输出区“逐文件命名预览”）与真实下载文件名一致；预览表可在生成前核对。

## 6. 验证命令与真实结果

### 6.1 静态检查

- 14 个内联 `<script>` 块逐块 `node --check` 全部通过（`node_check_fail=0`）；真实外部 script/link 为 0，favicon 为内联 data URI；运行时零外部请求。
- `v1.18.0` 出现 7 处（显示与运行兜底、注释）；`v1.17.0` 仅保留 2 处历史分区注释。

### 6.2 v1.18 专项 E2E（75/75 通过）

- `e2e-v118-security.py`：**37/37**（open/random 加密字典、空/错密码拒绝、AES-256 V5/R6/256、独立 owner `/O≠/U`、只读权限位、permissions 显式勾选回归、CSV 无 owner 列、localStorage 无密码、手机提示可见）。
- `e2e-v118-theme.py`：**17/17**（移动系统深色下首屏浅色、`color-scheme`、按钮触控尺寸、切换/持久化/reload/清除回默认、桌面回归）。
- `e2e-v118-naming.py`：**21/21**（pdf/jpg/png/大写扩展名预览矩阵、`{index:03d}` 补零、重复扩展名折叠、3 次真实下载文件名与产物有效性）。

### 6.3 回归与冒烟（74/74 + 冒烟通过）

- v1.17 随机密码 `e2e-v117-random.py`：**36/36**。
- v1.16 加密主 E2E `e2e-v116.py`：**34/34**。
- 边界负向 `e2e-v116-edge.py`：**4/4**。
- 回归冒烟 `regression-smoke_test.py`：输出 `SMOKE_TEST_PASSED`。

> 专项首跑的 2 个 FAIL（mobileHint 缺 id、permissions 用例 checkbox id 拼写与 actionability）均为测试脚本问题，修正后全绿；产品代码仅顺带补了 mobileHint 的语义化 id。详见 `implementation-notes.md` 第 4 节。

## 7. 归档文件

版本目录 `upgrade-versions/versions/v1.18.0/`：

```text
├── upgrade-plan.md            # 需求澄清、候选评分、范围、验收、回滚、测试计划
├── implementation-notes.md     # 实际改动、关键决策、第三方库局限、偏差修复、遗留
├── verification-report.md      # 静态检查、专项/回归/冒烟结果与零持久化核查
├── manifest.json              # 版本元数据、测试与变更文件
├── readme-（v1.18.0）.md       # 本 README 的版本目录副本
├── e2e-v118-security.py / e2e-security-output.txt
├── e2e-v118-theme.py   / e2e-theme-output.txt
├── e2e-v118-naming.py  / e2e-naming-output.txt
├── e2e-v117-random.py  / v117-output.txt
├── e2e-v116.py         / v116-output.txt
├── e2e-v116-edge.py    / edge-output.txt
├── regression-smoke_test.py / smoke-output.txt
├── static-check-final.txt
├── evidence/                  # 断言式补丁 apply-v118.py、static-check.py
└── code-snapshot.tar.gz
```

项目根目录同时保存 `pdf-watermark-tool_v1.18.0.html` 与本 `readme-（v1.18.0）.md`。含明文测试密码的临时清单与加密样本 PDF 不纳入归档。

## 8. Windows 本地备份

- 环境：`MYREMOTEPC`，Windows PowerShell 7.6.4；目标目录 `F:\我的小程序\pdf-watermark-tool`。
- 归档完成后将版本化 HTML、本 README 与 `v1.18.0-reports/` 子目录（含 `evidence/`、`e2e/`）下载到 F 盘，并用 `Get-FileHash -Algorithm SHA256` 与云端逐项比对。
- 最终本地路径、字节数与 SHA-256 以 `upgrade-versions/run-log.json` 中 v1.18.0 手动运行记录的 `local_backup` 对象为准；若文档在首次下载后更新导致哈希变化，按冲突保护规则保留旧副本并将最终文件另存为 `_retry` 后缀，不覆盖旧文件。
- 备份为副本，不替代云端版本目录与 `code-snapshot.tar.gz`，不覆盖或删除 F 盘既有版本。

## 9. 回滚方式

1. 云端快速回滚：将 `pdf-watermark-tool_v1.17.0.html` 复制覆盖 `pdf-watermark-tool.html`（v1.17 SHA `b09f063e…`）。
2. 版本目录回滚：使用 `upgrade-versions/versions/v1.17.0/code-snapshot.tar.gz` 恢复。
3. Windows 本地回滚：使用 `F:\我的小程序\pdf-watermark-tool\pdf-watermark-tool_v1.17.0.html`。
4. v1.18.0 自身归档位于 `upgrade-versions/versions/v1.18.0/`；record 后版本目录不可变，如需修正另起补丁版本，不覆盖历史。

## 10. 已知限制与离线安全确认

- 权限位 `/P` 为建议性、可被忽略；真正内容机密性由 AES-256 打开密码保证。持密者仍可截图/打印/提取图像/用忽略权限编辑器另存，离线工具无法阻止；水印已烧录像素。
- 手机端 AES-256 兼容性取决于阅读器；微信/QQ 内置预览或老旧阅读器可能不支持，请用专业阅读器打开。
- 手机浏览器强制深色属浏览器层，`color-scheme` 仅能缓解；个别国产内核需在浏览器设置中关闭强制深色。
- 随机打开密码仅存当次页面内存（v1.17 设计），未导出清单或复制即关闭/刷新则不可找回；清单 CSV 为明文敏感文件。
- ZIP 容器本身不加密；图片化水印不能防 OCR/截图/替换页面；SHA-256 仅检测篡改。
- 单文件 HTML，原生 JS，CSS/JS/图标/加密库全部内联，支持 `file://` 双击打开，默认零外部网络依赖；文件不上传，加密、随机密码生成与指纹均在浏览器本地完成。
- 本次为手动升级，未创建或修改任何定时任务；未执行 git push、生产发布、公开发布、删除用户数据、支付、凭据修改或对外消息发送。
- 代码深度重构（bug4）计划在 **v1.19.0** 独立版本进行，本版未做大规模重命名/拆分。
