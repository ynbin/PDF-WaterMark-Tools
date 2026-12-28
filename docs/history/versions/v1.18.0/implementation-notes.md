# v1.18.0 实施记录（Implementation Notes）

- 版本号：v1.18.0
- 触发时间：2026-12-06（用户主动发起的手动升级，非定时任务；`completed_triggers` 保持 7，`runs` 不追加）
- 基线版本：v1.17.0（工作主文件 SHA-256 `b09f063e05722892276483dbb38ec666ef34ef2717437e797fbe130f194f28c5`，3,397,170 bytes）
- 最终工作主文件：`pdf-watermark-tool.html`，3,402,623 bytes，SHA-256 `4560c9aecdfa4dcf3cbd1edfc4c2ec5509aa12b72ca35a11635591345c5558f7`
- 版本化副本：`pdf-watermark-tool_v1.18.0.html`（与工作主文件字节一致，SHA 相同）
- 升级方式：断言式补丁脚本 `evidence/apply-v118.py`（23 组精确替换，全部 `[ok]`，可从 `before-v118.html` 重放；重放命令见文末）

## 1. 需求来源与关键决策

用户在手机端（昆明，移动设备）实测 v1.17 后提出 4 项：

1. 【安全 bug】生成的加密 PDF 在手机上仍可不输密码编辑，还能“另存为没有水印的文件”。
2. 【bug】浅色模式在手机上无效。
3. 【优化】输出文件名占位符优化（默认模板对已含 `.pdf` 的源文件产出 `xxx.pdf.pdf` 双扩展名）。
4. 【重构】按通用编写规范重新梳理源代码，让程序员能看懂、可理解。

曾就“手机端加密实际现象（具体 App/是否完全免密）”与“重构节奏（本版同做或拆分）”发起一次澄清，用户在 120 秒内未响应。依据用户长期偏好“软件功能升级类任务中 AI 自主完成方案评估、技术取舍和细节决策，仅在目标不明或涉及不可逆外部操作时确认”，本次采用**候选 A：v1.18.0 聚焦修复 3 个 bug + 加密加固，第 4 项深度重构拆到 v1.19.0 独立版本**。

### 候选方案评分（节选，完整见 upgrade-plan.md）

| 方案 | 用户价值 | 可行性 | 回归风险 | 维护成本 | 可测试性 | 回滚难度 | 结论 |
|---|---|---|---|---|---|---|---|
| A 单文件精准补丁修 bug1/2/3 + 加密加固，重构拆 v1.19 | 高 | 高 | 低 | 低 | 高 | 低 | **选定** |
| B 本版同时深度重构约 4450 行业务代码 | 中 | 中 | 高（与安全修复耦合） | 中 | 中 | 中 | 否决，拆 v1.19 |
| C 拆多文件工程 + 构建回单文件 | 中 | 中低 | 高（改变交付形态） | 高 | 中 | 高 | 否决，违背 17 版离线单文件铁律 |

## 2. 实际改动清单（23 组替换，P01–P22，其中 P02 拆 a/b）

### 2.1 版本号（P01、P02a、P02b）

- 顶部 `#appVersion` 显示 `v1.18.0`（1 处）；3 处运行版本兜底（`|| 'v1.18.0'` 1 处、`: 'v1.18.0'` 2 处）同步。最终 HTML 中 `v1.18.0` 共 7 处；`v1.17.0` 仅保留 2 处历史分区注释（CSS/JS），非运行版本号。

### 2.2 bug2 移动浅色模式（P03–P06）

- **head 早期脚本默认浅色（P03）**：无手动保存偏好时由“跟随系统 `prefers-color-scheme: dark`”改为固定 `light`；用户手动切换后仍写入 `localStorage` 并优先读取。避免手机系统深色/浏览器强制深色导致首屏深色。
- **`color-scheme` 声明（P04/P05）**：`:root{color-scheme:light}` 与 `:root[data-theme="dark"]{color-scheme:dark}`，缓解手机浏览器对表单控件、滚动条与背景的强制反色。
- **移动端头部按钮排布（P06）**：`@media (max-width:859px)` 下 `.header-top{gap:8px}`、`.header-top .btn{flex:1 1 auto;min-width:120px}`，配合既有 `min-height:42px` 触控高度，主题按钮在换行布局中不被压缩。

### 2.3 bug1 加密加固（P07–P09、P10–P15、P22）

- **open/random 统一只读策略 + 独立随机 owner（P07）**：`applyPdfEncryption` 的 `open-password` 与 `random` 分支共用局部 `readOnlyEncryptOptions`：
  - `algorithm:'AES-256'`；
  - `ownerPassword: generateRandomPassword()`（16–18 位四类字符，**仅作为本次 `encryptPDF` 调用的局部变量参与 `/O` 派生**，不写入 `randomPwStore`、CSV、localStorage、ZIP manifest、run-log、报告或控制台）；
  - `allowPrinting:true`、`allowHighQualityPrint:true`，`allowModifying/Copying/Annotating/FillingForms/Extraction/Assembly:false`。
  - 用打开密码（user）打开时，标准阅读器按 `/P` 限制修改/复制/批注/提取/组装（仅允许打印）；owner 密码无人知晓，无法在阅读器中解除限制。
- **permissions 高级模式保持不变**：仍由用户自设 owner 密码 + 勾选 8 个权限位（v1.16 行为），不破坏既有能力；专项 E2E 显式勾选 modify/copy/print 后 `/P` 对应位置 1（实测 `P=0xfffffadc`）。
- **UI 与国际化（P08–P15、P22）**：
  - 新增 `#securityMobileHint`（`.security-mobile-note` 样式 P22）：说明 AES-256 需较新阅读器、微信/QQ 内置预览或老旧阅读器可能不支持/忽略权限、请下载后用专业阅读器打开；并诚实说明离线加密无法阻止持密者截图/打印为 PDF/提取图像/忽略权限编辑器另存。
  - 更新 `security.note`（HTML + zh/en）：说明 open/random 默认“只读+打印”、独立 owner 不保存、`/P` 为建议性可被绕过、水印烧录像素、ZIP 不加密、SHA-256 仅检测篡改。
  - 更新 `security.modeHint`（HTML + zh/en）：准确描述两种真正加密模式与 permissions 模式差异、随机密码仅当次内存。

### 2.4 bug3 输出占位符（P16–P21）

- **语义修正（P19）**：`nameContextForItem` 中 `original` 由“含扩展名全名 `base`”改为“不含扩展名主名 `name`”（与 `{name}` 同义）；`ext` 由无点 `pdf` 改为含点小写 `.pdf`/`.jpg`。
- **`{index:03d}` 格式支持（P20）**：替换正则由 `/\{([a-zA-Z]+)(?::\d+)?\}/g` 升级为 `/\{([a-zA-Z]+)(?::([^}]+))?\}/g`，对 `{index:03d}`/`{index:3}` 等格式按宽度 1–12 补零（`padStart`），修复此前 `03d` 含字母 `d` 导致占位符原样残留的问题。
- **末尾统一扩展名 + 智能去重（P21）**：
  1. 已以目标扩展名结尾时，折叠连续重复（`sample-a.pdf.pdf` → `sample-a.pdf`，正则 `(\.pdf)+$`）；
  2. 否则先去除末尾任意 1–10 位字母数字扩展名（`photo.jpg` → `photo`）再补 `.pdf`/`.zip`；
  3. 超长截断时保留目标扩展名。
- **提示文案（P16/P17/P18）**：zh/en 与 HTML 静态 `name.pdfHint` 同步说明 `{original}` 不含扩展名、`{ext}` 含点、`{index:03d}` 补零与自动去重。

## 3. 关键技术决策与第三方库局限（如实记录）

1. **独立随机 owner 而非 owner=user**：v1.17 及以前 `encryptPDF` 内部 `ownerPassword = options.ownerPassword || userPassword`，且 open/random 未传权限选项导致 owner=user、`/P` 全开——持打开密码者即所有者，可在阅读器中解除限制。v1.18 显式传入独立随机 owner（不记录），使标准阅读器在 user 密码下只能按收紧后的 `/P` 操作。
2. **不重写内联加密库 `@pdfsmaller/pdf-encrypt@1.2.0`**：审计发现其 `buildPermissions` 基础掩码 `0xFFFFF000 | 0xC0` 强制置位 fill-forms（`0x40`）与 accessibility（`0x80`）位，且后 4 个权限常量（FILL_FORMS=`0x100`、EXTRACT=`0x200`、ASSEMBLE=`0x400`、PRINT_HQ=`0x800`）与标准 PDF 位编号（`0x40/0x80/0x100/0x200`）存在偏移。本次 open/random 模式显式关闭 modify/copy/annotate/assembly（标准位 `0x8/0x10/0x20/0x100`，库前 4 位映射正确），实测 pikepdf `modify_other/extract/modify_annotation/modify_assembly` 均为 False；fill-forms/accessibility 被基础掩码强制允许，但产物为图片型 PDF（无表单字段），实际风险可忽略。**库权限位映射偏移与基础掩码强制位列为 v1.19 重构/加密库评估项**（替换或补丁第三方库需重跑全部加密回归，不在本安全修复版扩范围）。
3. **PDF 权限位的根本局限（必须诚实告知）**：`/P` 是建议性（advisory），阅读器可忽略；“另存为”在打开授权后通常不受 `/P` 限制；水印烧录在页面像素中，持正确密码者仍可截图、打印为 PDF、提取页面图像或用忽略权限的编辑器另存。离线单文件工具不具备在线 DRM，无法阻止“持密者另存无水印副本”。v1.18 能做的是：强制内容加密（无密码打不开）、收紧 `/P`（尊重权限的标准阅读器进入只读+打印）、独立随机 owner（不记录、无法在阅读器解除）、强随机密码与明确 UI 告知。
4. **手机“完全免密打开”无法在云主机复现**：vm 无真实手机，本版以标准加密字典审计（V5/R6/256、`/O≠/U`、`/P` 位、空/错密码拒绝）+ 权限加固 + 手机兼容指引覆盖；若用户后续提供具体 App（微信/QQ/WPS/系统阅读器）与现象，再在 v1.19+ 评估 AES-128/RC4 兼容备选（需显著标注弱加密风险）。
5. **bug4 深度重构拆 v1.19.0**：项目为 9393 行单文件（含 14 个内联第三方库块，业务主块约 4450 行），v1.6–v1.17 均直接补丁维护；本版与安全修复耦合做大面积重命名/拆分回归风险高，按技能“单版本一个连贯主题、范围膨胀拆分”原则独立为 v1.19.0（业务代码分区、模块地图、JSDoc、统一命名与错误处理；第三方压缩库块保持原样）。

## 4. 验证过程中的偏差与修复（均为测试脚本问题，非产品缺陷）

1. **mobileHint 选择器缺失（首跑 1 项 FAIL）**：新增的 `#securityMobileHint` 初始只加了 class 未加 `id`，E2E `page.is_visible('#securityMobileHint')` 匹配不到。修复：在 P09 补丁的 `<p>` 上补 `id="securityMobileHint"`，恢复 v1.17 基线重放全部 23 组补丁（验证可重放性），重跑后 PASS。
2. **permissions 用例 checkbox 超时与 id 拼写（首跑 1 项 FAIL）**：
   - 脚本误写 `#permAllowModify`，产品真实 id 为 `#permAllowModifying`（带 ing），导致 `page.check` 等待不存在元素超时、JS 勾选静默跳过 modify（copy 拼写正确故 `0x10` 置位）。
   - 修正 id 后，自定义 checkbox 控件的 Playwright actionability 仍可能受 label/样式影响，改为 `page.evaluate` 置位 `checked=true` 并派发 `change` 事件，稳定覆盖 `collectSecuritySettings` 的 `.checked` 读取路径；同时增加 `perm-options-field-visible` 诊断（`fieldHidden=false`、`display=block`、`box=13x13`，证明权限区 UI 正常可见）。修复后 security 专项 37/37。
3. **smoke 版本断言过时**：`regression-smoke_test.py` 第 89 行硬编码 `#appVersion == "v1.17.0"`，v1.18 产物下 AssertionError；更新为 `v1.18.0` 后 `SMOKE_TEST_PASSED`。
4. **v1.16 回归样本被清理**：`/tmp/pdf-encrypt-check/sample-text.pdf` 在云主机 /tmp 清理后不存在，而 e2e-v116.py / e2e-v116-edge.py 不自带样本生成；用 reportlab 重建 2 页 A4 夹具后回归通过（样本仅测试用，不归档）。
5. 回归脚本 OUT 路径隔离：v1.17/v1.16 脚本原硬编码 `/tmp/v117-build/e2e`、`/tmp/v116-build/e2e`，运行前 sed 到 `/tmp/v118-build/regression-out/`，避免写入旧目录；脚本内 HTML 路径仍指向工作主文件（v1.18），构成对 v1.18 的兼容性回归。

## 5. 已知观察与遗留（不在本安全修复版擅自改动）

- 加密库 `@pdfsmaller/pdf-encrypt@1.2.0` 权限位映射偏移与基础掩码强制 fill-forms/accessibility：见第 3.2 节，列 v1.19 评估。
- `/P` advisory、持密者另存/截图/打印/提取图像无法被离线工具阻止：已在 UI 与 README 明确，避免过度承诺。
- 手机浏览器强制深色属浏览器层行为，`color-scheme` 可缓解但不能保证所有国产内核完全一致；README 附手机自测指引。
- 手机端“完全免密打开”需真实设备/App 信息才能精准复现；本版以标准审计与兼容说明覆盖。
- bug4 代码规范化重构为 v1.19.0 独立版本，本版不做大规模重命名/拆分。
- 本次为手动升级，未创建/修改任何定时任务；未执行 git push、生产发布、公开发布、删除用户数据、支付、凭据修改或对外消息发送。

## 6. 回滚方式

1. 云端快速回滚：将 `pdf-watermark-tool_v1.17.0.html`（SHA `b09f063e…`）复制覆盖 `pdf-watermark-tool.html`；补丁前备份 `/tmp/v118-build/before-v118.html` 同 SHA。
2. 补丁重放/回退：`cp /tmp/v118-build/before-v118.html <工作主文件>` 后 `python3 /tmp/v118-build/apply-v118.py` 可从 v1.17 基线重新应用；反向回滚直接用 v1.17 副本覆盖即可。
3. 版本目录回滚：使用 `upgrade-versions/versions/v1.17.0/code-snapshot.tar.gz` 恢复；v1.18.0 自身归档为不可变新增目录，保留或删除均不影响 v1.17 及以前。
4. Windows 本地回滚：使用 `F:\我的小程序\pdf-watermark-tool\pdf-watermark-tool_v1.17.0.html`（v1.18 备份为新增 `v1.18.0-reports/`，不覆盖 v1.17 目录）。

## 7. 补丁可重放命令

```bash
cp /tmp/v118-build/before-v118.html \
   "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
python3 /tmp/v118-build/apply-v118.py   # 期望输出：OK applied 23 patches; new size=3402623 bytes
```
