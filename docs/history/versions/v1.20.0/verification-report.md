# v1.20.0 验证报告（Verification Report）

- 版本：v1.20.0（加密权限模型收敛重构 + permissions 详情文案修正 + 加密库权限位映射评估）
- 基线：v1.19.0，`pdf-watermark-tool_v1.19.0.html`，SHA-256 `8b60b355647f678ed91b7f78c7bd0349bc4942dba26c6fbce4ce1ada341b18b2`，3,404,663 bytes
- 产物：`pdf-watermark-tool.html` / `pdf-watermark-tool_v1.20.0.html`，SHA-256 `53bded0c44d3bb2d48ef8e042efe19fe64f7c9516a584d9438945f1577f0f5c8`，3,405,808 bytes
- 执行时间：2026-12-06（Asia/Shanghai）
- 执行环境：云主机 vm（Linux）；Node v22.23.4、Python 3.12.11、pypdf 5.9.0、pikepdf 10.5.1、Playwright Python、Chromium `/usr/local/bin/chromium`（headless `--no-sandbox --disable-dev-shm-usage`）、reportlab 4.4.1

## 1. 静态检查

复用 v1.19 归档 `static-check.py`（提取全部内联 `<script>` 块逐块 `node --check`，统计外部 http(s) 引用），对补丁后的工作主文件执行：

- 内联 script 块：**14 个，全部 `node --check` 通过**（block_00 … block_13）。
- 外部 http script 标签：**0**；外部 http link 标签：**0**（离线单文件、无外部请求）。
- 产物 SHA-256 与字节数与版本化副本一致（见上）。
- 补丁为断言式（`apply-v120.py`，9 个替换组 P01–P08，P02 拆 a/b），每组 old 命中数不符即中止、不写回；补丁前基线 `/tmp/v120-build/before-v120.html` 与 v1.19 主文件 SHA 一致（`8b60b355…`），可重放。

## 2. 专项 E2E：`e2e-v120-permissions-refactor.py`（41/41 通过）

浏览器内真实生成 PDF，再用 pypdf/pikepdf 独立校验加密结构、`/P` 权限位与详情文案。固定假密码（`OwnerTest-2026`）仅为测试夹具，脚本输出不打印密码值。

### 2.1 permissions 模式 `/P` 位矩阵（直接读加密字典 `/P` 整数，权威证据）

permissions 模式为「空 user 打开免密 + 用户设置 owner + 按勾选声明权限」。三组勾选：

| 用例 | UI 勾选 | 实测 `/P`（无符号 32 位） | 期望用户位 | 结论 |
|---|---|---|---|---|
| A1 仅打印 | 打印开，其余关 | `0xfffff8c4` | set `0x0804`（bit3 打印 + bit12 高清打印）；clear `0x0738`（修改/复制/批注/表单/提取/组装） | PASS |
| A2 全选 | 6 项全勾 | `0xfffffffc` | set `0x0f3c`（bit3/4/5/6/9/10/11/12 全置）；clear `0` | PASS |
| A3 全不勾 | 6 项全关 | `0xfffff0c0` | set `0`；clear `0x0f3c`（8 个用户位全清） | PASS |

- 保留位恒为 1：三组均满足 `(P & 0xFFFFF0C0) == 0xFFFFF0C0`（PDF bit7/8 与 bit13–32 保留位）。
- 解密级别（每组）：`pypdf decrypt('') == 1`（空 user 打开免密）、`decrypt(owner) == 2`（owner 级别）、`decrypt('WrongPass-99') == 0`（错误密码拒绝）。
- 加密字典：`/V=5 /R=6 /Length=256`（AES-256）。
- pikepdf 空 user 身份 `allow.print_lowres` 与打印勾选一致（A1/A2=True，A3=False）。
- 产品简化绑定复核：`allowHighQualityPrint` 跟随 `allowPrinting`、`allowExtraction` 跟随 `allowCopying`（`collectSecuritySettings`），故 A1 打印时高清打印置位、A2 复制时提取置位，与上表一致。

### 2.2 详情文案修正（R2）

- A1/A2/A3 permissions 产物详情 `#detailEncryption` 均显示「已加密（AES-256 权限声明，打开免密；编辑等操作需所有者密码）」，且**不含**「打开密码」字样（旧文案「已加密（AES-256 打开密码）」对空 user 的 permissions 模式属误导，已修正）。
- B1 不加密（none）产物详情显示「未加密（图片化水印）」，覆盖 `encryptionStatusKey` 的 `!encrypted` 分支。
- random/open 两态文案由 v1.19 专项回归（38/38）与 v1.16 回归（34/34）间接覆盖，本版未重复生成。

### 2.3 安全与离线

- `A1-localstorage-no-owner`：localStorage 不含 permissions owner 密码（密码不持久化）。
- 每组 `*-no-pageerror`、`*-no-external-request` 均通过（无页面错误、无 http(s) 请求）。

## 3. 全量回归（重构行为等价，既有能力不破坏）

| 套件 | 脚本 | 结果 |
|---|---|---|
| v1.19 专项（random 空 user+随机 owner+仅打印 / open 只读回归） | `e2e-v119-random-owner.py` | **38/38 PASS** |
| v1.16 主 E2E（默认/open/permissions/校验/指纹/CSV/ZIP/预览拦截） | `regression/e2e-v116.py` | **34/34 PASS** |
| v1.16 边界负向（超长 UTF-8 密码、加密失败不回退明文） | `regression/e2e-v116-edge.py` | **4/4 PASS** |
| 冒烟（导入/生成/筛选/键盘/移动端/取消） | `regression/regression-smoke_test.py`（版本断言更新为 v1.20.0） | **SMOKE_TEST_PASSED** |

说明：

1. v1.19 专项 38/38 在 v1.20 补丁后的主文件上复跑通过，直接证明 R1 加密选项收敛对 random/open 两条路径行为等价（random 只读产物 `/P=0xfffff8c4` 与 v1.19 基线逐位一致）。
2. v1.16 主回归 34/34 含 permissions 模式生成与断言，未因详情文案改动而失败（其断言针对加密结构与流程，不依赖旧详情文案字面量）。
3. 冒烟脚本原硬编码 `#appVersion == "v1.19.0"`，v1.20 升级后在 `/tmp/v120-build/regression-smoke-v120.py` 副本中将断言更新为 `v1.20.0` 后通过；v1.19 归档内原始脚本保持不可变，未改动。

## 4. 加密库权限位映射评估（C 项，结论：无 bug，不改第三方库）

针对 v1.19 验证报告第 5 节第 5 点「库基础掩码强制 fill-forms/accessibility 位、后 4 个权限常量相对标准位偏移 2」的旧措辞，本轮结合内联库源码与 v1.20 专项 `/P` 实测重新复核，**纠正如下**：

1. **`0x40/0x80` 是 PDF 保留位，不是 fill-forms/accessibility。** PDF 权限位编号从 bit1 起：bit7（值 `0x40`）、bit8（值 `0x80`）为规范保留位，要求置 1；表单填写是 **bit9（值 `0x100`）**，内容提取是 **bit10（值 `0x200`）**。内联库 `buildPermissions`（约 L2609–2624）基础掩码 `0xFFFFF000 | 0xC0` 置位的正是 bit7/bit8 与 bit13–32 保留位，符合规范。
2. **8 个 `allow*` 映射正确**：bit3 打印（`0x0004`）、bit4 修改（`0x0008`）、bit5 复制（`0x0010`）、bit6 批注（`0x0020`）、bit9 表单（`0x0100`）、bit10 提取（`0x0200`）、bit11 组装（`0x0400`）、bit12 高清打印（`0x0800`）；库默认 `allow* !== false` 即置位，`computePerms`（约 L2785–2817）生成 AES-256 `/Perms`，AES 字典 `/P` 写入（约 L3103）。
3. **产品层传参显式且正确**：`collectSecuritySettings`（约 L5338–5360）对 permissions 显式传布尔；`allowExtraction = allowCopying`、`allowHighQualityPrint = allowPrinting` 是 UI 简化绑定（界面仅 6 个勾选框，无独立提取/高清打印项），非漏配。
4. **实测佐证**：A1 仅打印 `/P=0xfffff8c4`（bit3+bit12+保留位，表单 bit9=0 正确关闭）；A2 全选 `/P=0xfffffffc`（bit3–6、bit9–12 全置）；A3 全不勾 `/P=0xfffff0c0`（仅保留位）。三组均与标准位定义和产品勾选一致。

**结论**：内联加密库 `@pdfsmaller/pdf-encrypt@1.2.0` 的权限位映射与产品传参均无 bug，本版不修改第三方库源码；旧报告中「偏移 2 / 强制 fill-forms」的表述系位编号混淆，以此处复核为准。图片型 PDF 无表单字段，保留位恒 1 无实际副作用。

## 5. 密码与隐私安全核查

- 本版不新增任何密码持久化路径；permissions owner 密码仍仅在本次加密调用局部变量与页面内存中使用，不写入 localStorage、结果 CSV、ZIP manifest、run-log、版本报告或控制台。
- 对 `/tmp/v120-build/*.txt` 全部测试输出扫描固定夹具密码字面量（`OwnerTest-2026`、`TestOpenPw-2026`、`WrongPass-99`）：**0 命中**（脚本 `record` 只输出级别/位掩码/长度，不打印密码值）。
- E2E 脚本内仅含固定测试夹具密码，非真实用户密码；含明文密码的测试产物目录 `/tmp/v120-build/e2e-perm/` 不归档。
- 真实随机 owner 密码（random 模式）本版未改动其生成与内存生命周期；v1.19 已验证其不进入任何持久化与归档。

## 6. 已知局限与诚实声明

1. `/P` 权限位为建议性（advisory）：合规阅读器在编辑/复制/批注/提取时要求 owner 密码，但忽略权限的编辑器、部分手机 App 或专业工具可能绕过；离线单文件工具无法实现 DRM 级强制。
2. permissions 模式与 random 模式均为「打开免密」：任何拿到文件者均可查看/打印（内容仍由 AES-256 加密，空 user 由阅读器自动派生密钥）；owner 密码仅用于合规阅读器解除编辑限制。
3. 水印烧录在页面像素，可阻止普通文本选择，但不能阻止 OCR、截图、打印为 PDF、提取页面图像或图像编辑。
4. 本版为行为等价的小步收敛重构，未拆分 `bindEvents`/`onParamChange` 超大函数、未做 `el/state` 模块化与 `pwa/` 构建链改造（顺延 v1.21，建议先建 Git 与单元测试）；permissions 详情权限明细弹窗、extraction/highQuality 与 print/copy 的 UI 解耦因改变交互契约，列为非目标，需用户另行确认。
5. 加密库权限位映射已验证正确，无需升级/替换；若未来引入表单型 PDF 或需要独立提取/高清打印勾选，再评估 UI 解耦与库升级。

## 7. 复现命令

```bash
# 静态检查（14 块 node --check + 外链）
python3 upgrade-versions/versions/v1.19.0/static-check.py   # 对当前工作主文件执行

# v1.20 专项 E2E（需 Chromium + pypdf + pikepdf + reportlab）
python3 /tmp/v120-build/e2e-v120-permissions-refactor.py

# 回归（v1.19 专项 / v1.16 主回归 / edge / smoke）
python3 /tmp/v120-build/reg-v119 对应脚本 e2e-v119-random-owner.py
python3 /home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.19.0/regression/e2e-v116.py
python3 .../regression/e2e-v116-edge.py
python3 /tmp/v120-build/regression-smoke-v120.py   # 版本断言已更新为 v1.20.0
```

## 8. 结论

v1.20.0 专项 41/41、v1.19 回归 38/38、v1.16 主回归 34/34、edge 4/4、smoke 通过、静态检查全绿、零外部请求、测试输出无密码明文。加密三分支选项构建已收敛为 `buildEncryptionOptions`（产物 `/P` 与 v1.19 逐位等价），permissions 模式详情文案修正为「权限声明/打开免密」，加密库权限位映射经 `/P` 矩阵复核确认正确、无需改库。本次为行为不变的可验证重构，open-password / random / permissions / none 四模式公开行为与 v1.19 保持一致。
