# v1.19.0 实施记录（Implementation Notes）

- 版本：v1.19.0（MINOR）
- 基线：v1.18.0（SHA `4560c9ae…`，3,402,623 bytes）
- 最终：`pdf-watermark-tool.html` / `pdf-watermark-tool_v1.19.0.html`（SHA `8b60b355647f678ed91b7f78c7bd0349bc4942dba26c6fbce4ce1ada341b18b2`，3,404,663 bytes）
- 补丁：`/tmp/v119-build/apply-v119.py`（断言式，34 个替换组 P01–P33，P02 拆 a/b；任一锚点命中数不符即中止不写回；可由 `before-v119.html` 重放）

## 1. 触发与目标

用户在 v1.18.0 交付后立即反馈：“随机密码 16-18 位密码生成 PDF 功能有误，现在打开就要求输入密码，正确的需求是除了打开和打印，其他必须输入密码”。

根因：v1.17 引入 random 模式时把每文件随机密码作为 **user 打开密码**（`encryptPDF(bytes, randomPassword, opts)`）；v1.18 加固时 random 分支仍以 `security.randomPassword` 作 user，并额外生成一个不记录的 owner，导致打开即弹密码。用户要的是 PDF 标准的 **空 user（打开免密）+ 非空 owner（权限密码）+ `/P` 仅打印** 模型，与 v1.16 已验证的 permissions 模式同源。

## 2. 方案决策

- **选定方案 A**：random 改为 `encryptPDF(bytes, '', { 只读权限位, ownerPassword: security.randomPassword })`；复用现有随机密码生成器（16–18 位四类字符）、`randomPwStore` 内存 Map、CSV 导出与详情显隐管线。
- 否决方案 B（保留两级密码：打开 user + 编辑 owner）：与“打开免密”明确要求冲突，体验冗余。
- 否决方案 C（移除 random 模式并入 permissions）：破坏 v1.17 已有的随机生成/CSV/详情 UI 与 E2E，改动面大；A 复用管线风险最低。
- **版本号决策**：采用 v1.19.0（MINOR）而非 v1.18.1（PATCH）。理由：random 产物的打开方式、UI 文案、CSV 列契约均发生用户可感知的行为变更，且新增 owner 权限密码模型与专用详情状态；项目历史手动升级一贯使用 minor `.0`（v1.5.0–v1.18.0），v1.18.0 已 record/交付/备份不可变。原计划 v1.19 的源代码深度重构顺延 **v1.20.0**，避免与本次安全语义修复耦合。

## 3. 实际改动（仅 `pdf-watermark-tool.html`，34 组断言替换）

### 3.1 核心加密分支（P03）

`applyPdfEncryption` 重构：
- 抽出只读权限位模板 `readOnlyPermOptions`（AES-256；`allowPrinting/allowHighQualityPrint=true`；`allowModifying/Copying/Annotating/FillingForms/Extraction/Assembly=false`），不再在模板内自带 owner。
- `open-password`：`encryptPDF(bytes, security.openPassword, Object.assign({}, readOnlyPermOptions, { ownerPassword: generateRandomPassword() }))`——保持 v1.18 行为（user=用户打开密码，独立随机 owner 不记录）。
- `random`：`encryptPDF(bytes, '', Object.assign({}, readOnlyPermOptions, { ownerPassword: security.randomPassword }))`——**user 传空（打开免密），owner=每文件随机权限密码（存内存 Map，可主动导出 CSV）**。
- `permissions` 分支保持不变（user=`''`，owner=`security.ownerPassword`，权限按勾选）。

### 3.2 密码清单 CSV（P04）

`buildRandomPasswordCsv` 表头第 4 列由“打开密码”改为“所有者权限密码（打开/打印免密，编辑需密码）”；数据行仍取 `randomPwStore[uid]`，机制不变。

### 3.3 UI 与中英文案（P05–P12、P13–P32）

- 模式下拉选项 `security.modeRandom`、`security.modeHint`、`security.randomLabel`、`security.randomHint`、`security.randomWarn`、`security.note`、`security.exportList`、`detail.randomPassword` 全部改为“所有者/权限密码、打开与打印免密、编辑等操作需密码”语义（zh/en 同步）。
- 新增 `detail.encryptedRandom`（zh/en）：random 模式详情加密状态显示“已加密（AES-256 随机权限密码，打开/打印免密）”。
- 详情加密状态渲染分支（P33）：`item.encryptionMode === 'random'` 时使用 `detail.encryptedRandom`，其余仍用 `detail.encryptedAes`。
- 版本号运行值 v1.18.0→v1.19.0（顶部 `#appVersion` 显示 + 3 处运行兜底；L14/L5852 等描述 v1.18 改动的历史注释保留原版本字样）。

### 3.4 未改动

- open-password、permissions 两条加密分支的调用形态与权限语义；水印烧录、命名去重、队列、ZIP、结果 CSV、历史、主题、移动端布局等无关模块。
- 第三方内联加密库 `@pdfsmaller/pdf-encrypt@1.2.0` 源码（`encryptPDF_AES256` 已支持空 user 密码派生 `/U` 并加密全部对象，v1.16 permissions 模式已验证）。
- `randomPwStore` 内存 Map 生命周期（生成流程 L8204–8236、重置 L7133/L8345、详情显隐、导出事件）。

## 4. 实施中的偏差与修复（均为测试脚本问题，非产品缺陷）

1. **P33 缩进断言失败**：详情加密状态 `if (el.detailEncryption)` 实际为 4 空格缩进，补丁初版误写 6 空格；断言式脚本在全部通过前不写回，修正后重跑成功。
2. **专项 E2E 选择器错误**：`#randomLabel` 元素本身无 id（是 `data-i18n="security.randomLabel"` 的 `<span>`），初版 `page.text_content('#randomLabel')` 超时；改为属性选择器 `[data-i18n="security.randomLabel"]`。
3. **pikepdf owner `allow` 假设错误**：初版断言“owner 密码打开后 `pdf.allow` 全 True”，实测 pikepdf 10.5.1 的 `allow` 始终报告加密字典静态 `/P` 位（`0xfffff8c4`，仅打印），不随 user/owner 打开身份变化，且无 `is_owner` 属性。owner 身份的权威证据改为 **pypdf `decrypt(pw)==2`**（owner 级别），另保留 `random-owner-open-ok` 验证 owner 密码可被 pikepdf 接受。空 user 身份下的 `/P` 仅打印由 pikepdf `allow` 6 项断言覆盖。

## 5. 关键技术事实（复核）

- 加密库 `encryptPDF_AES256(pdfBytes, userPassword, ownerPassword, options)`：`userPassword=''` 时 `encodePasswordAES256('')` 与 `computeUandUE` 正常派生空 user 的 `/U`，文件密钥仍 AES-256 加密全部对象；`ownerPassword` 非空派生 `/O` 与 `/OE`。
- pypdf `decrypt` 返回：0 失败、1 user、2 owner。空 user PDF 用 `decrypt('')` 返回 1；随机 owner 密码 `decrypt(pw)` 返回 2；错误非空密码返回 0。
- 空 user 身份 pikepdf `pdf.allow`：`print_lowres/print_highres=True`，`modify_other/extract/modify_annotation/modify_assembly/modify_form=False`。
- `/P=0xfffff8c4`：低 12 位含 print(0x4) 与库基础掩码强制的 fill-forms(0x40)/accessibility(0x80)；图片型 PDF 无表单，强制位无实际影响。

## 6. 遗留问题与下一版本建议

1. **源代码深度重构顺延 v1.20.0**：业务分区/模块地图/JSDoc/统一命名（v1.18 第 4 项）。
2. **permissions 模式详情文案**：当前复用“已加密（AES-256 打开密码）”，但 permissions 实为空 user；建议 v1.20 统一为“已加密（AES-256，权限声明/打开免密）”。
3. **加密库权限位映射**：后 4 个权限常量相对标准位偏移 2、基础掩码强制 fill-forms/accessibility；图片型 PDF 风险低，v1.20 评估是否升级/替换加密库或在文档中明确。
4. **手机阅读器兼容**：若用户后续提供具体 App 名称/截图，再评估 AES-128/RC4 兼容备选（需标注弱加密风险）；当前按标准 owner-only 权限模型交付。
5. `/P` 为建议性权限，离线工具无 DRM；已在 UI 说明、验证报告与最终汇报中诚实告知。

## 7. 回滚方式

- 云端：用 `pdf-watermark-tool_v1.18.0.html`（SHA `4560c9ae…`）覆盖工作主文件；补丁前基线 `/tmp/v119-build/before-v119.html` 同 SHA。
- 版本归档：`upgrade-versions/versions/v1.18.0/code-snapshot.tar.gz` 可恢复 v1.18 源码。
- Windows：`F:\我的小程序\pdf-watermark-tool\pdf-watermark-tool_v1.18.0.html` 与 `v1.18.0-reports\`。
- v1.19.0 归档一经 record 不可变；如需修正另起补丁版本，不覆盖历史。
