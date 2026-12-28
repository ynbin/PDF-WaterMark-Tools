# v1.19.0 验证报告（Verification Report）

- 版本：v1.19.0（random 模式语义修正：打开/打印免密，编辑等操作需随机所有者密码）
- 基线：v1.18.0，`pdf-watermark-tool_v1.18.0.html`，SHA-256 `4560c9aecdfa4dcf3cbd1edfc4c2ec5509aa12b72ca35a11635591345c5558f7`，3,402,623 bytes
- 产物：`pdf-watermark-tool.html` / `pdf-watermark-tool_v1.19.0.html`，SHA-256 `8b60b355647f678ed91b7f78c7bd0349bc4942dba26c6fbce4ce1ada341b18b2`，3,404,663 bytes
- 执行时间：2026-12-06（Asia/Shanghai）
- 执行环境：云主机 vm（Linux）；Node v22.23.4、Python 3.12.11、pypdf 5.9.0、pikepdf 10.5.1、Playwright Python、Chromium `/usr/local/bin/chromium`（headless `--no-sandbox --disable-dev-shm-usage`）、reportlab 4.4.1

## 1. 静态检查

复用 v1.18 归档 `static-check.py`（提取全部内联 `<script>` 块逐块 `node --check`，统计外部 http(s) 引用）：

- 内联 script 块：**14 个，全部 `node --check` 通过**（block_00 … block_13）。
- 外部 http script 标签：**0**；外部 http link 标签：**0**（离线单文件、无外部请求）。
- 产物 SHA-256 与字节数与版本化副本一致（见上）。

## 2. 专项 E2E：`e2e-v119-random-owner.py`（38/38 通过）

浏览器内真实生成 PDF，再用 pypdf/pikepdf 独立校验加密结构与权限。固定假密码仅为测试夹具，脚本输出不打印真实随机密码。

### 2.1 random 新模式（空 user + 随机 owner + 仅打印 /P）

- `random-encrypted`：产物 `is_encrypted=True`。
- `random-empty-user-code1`：pypdf `decrypt('') == 1`（**空密码即 user 身份，打开免密**）。
- `random-owner-code2`：pypdf `decrypt(随机owner密码) == 2`（**owner 级别，权限密码正确**）。
- `random-wrong-pw-code0`：错误非空密码 `decrypt('WrongPass-99') == 0`。
- `random-aes256-v5r6`：加密字典 `/V=5 /R=6 /Length=256`（AES-256）。
- 空 user 身份（pikepdf `password=''`）权限位：
  - `random-user-print-low=True`、`random-user-print-high=True`（允许打印，含高质量打印）；
  - `random-user-deny-modify/extract/annotate/assemble/form = False`（修改、提取、批注、组装、表单均拒绝）。
- `random-owner-open-ok`：owner 密码可被 pikepdf 接受并成功打开（owner 解锁；pikepdf 的 `allow` 静态报告 `/P`，owner 身份权威判定以 pypdf `decrypt==2` 为准）。
- 密码清单 CSV：
  - `random-csv-header-owner`：表头第 4 列为“所有者权限密码（打开/打印免密，编辑需密码）”；
  - `random-csv-header-not-old-open`：不再使用旧的孤立“打开密码”列名；
  - `random-csv-data-row-pw`：CSV 数据行密码与结果详情显示的随机 owner 密码一致。
- 安全与离线：`random-localstorage-no-pw`（localStorage 无密码）、`random-no-pageerror`、`random-no-external-request`。
- UI 文案：`random-ui-label-free`（标签含“权限密码/免密”）、`random-ui-hint-open-free`、`random-ui-note-semantics`、`random-ui-export-label`；`random-detail-encryption-label`（详情加密状态显示“已加密（AES-256 随机权限密码，打开/打印免密）”）。
- 随机密码格式：`random-pw-format` 匹配 `^[A-Za-z0-9!@#$%^&*\-_=+?]{16,18}$`（本次实测长度 16，生成器覆盖 16/17/18）。

### 2.2 open-password 模式回归（13 项，全部通过）

`audit_open_readonly`：open 模式仍需打开密码（空密码 `decrypt('')==0`、错误密码 `==0`、正确密码 `code=1`）、AES-256/V5/R6、独立随机 owner（`/O != /U`，各 48B）、user 身份下打印允许而 modify/extract/annotate/assemble 拒绝；无 pageerror、无外部请求。证明本次重构未破坏 open-password 模式。

## 3. 全量回归（既有能力不破坏）

| 套件 | 脚本 | 结果 |
|---|---|---|
| v1.16 主 E2E（默认/open/permissions/校验/指纹/CSV/ZIP） | `regression/e2e-v116.py` | **34/34 PASS** |
| v1.16 边界负向（超长 UTF-8 密码、加密失败不回退明文） | `regression/e2e-v116-edge.py` | **4/4 PASS** |
| 冒烟（导入/生成/筛选/键盘/移动端/取消） | `regression/regression-smoke_test.py`（版本断言更新为 v1.19.0） | **SMOKE_TEST_PASSED** |

说明：v1.17/v1.18 的 random 旧 E2E 基于“随机密码=打开密码(user)”旧语义，v1.19 语义变更后其 random 断言不再适用，已由本版 `e2e-v119-random-owner.py` 全面取代；v1.17/v1.18 归档脚本保留为历史证据，不要求在 v1.19 全绿。v1.16 的 open/permissions 回归与 edge、smoke 均通过，说明 open-password 与 permissions 两条未改动分支及水印/命名/队列等主流程无回归。

## 4. 密码与隐私安全核查

- 随机 owner 密码仅在生成时存在于模块级内存 Map（`randomPwStore`）与本次加密调用局部变量；不写入 localStorage、结果 CSV、ZIP manifest、run-log、版本报告或控制台。
- 主动导出的“随机权限密码清单”CSV 为明文敏感文件（v1.17 起的可选能力，本版保留并改列名/说明），由用户自行保管；归档目录不包含任何含真实密码的 CSV/PDF（`/tmp/v119-build/e2e-random/` 下的夹具产物不归档）。
- 对 4 份测试输出做真实密码子串扫描：`e2e-random-output.txt`、`regression-out-v116.txt`、`regression-out-edge.txt`、`regression-out-smoke.txt` 均 **不含** 本次真实随机密码。
- E2E 脚本内仅含固定测试夹具密码（如 `TestOpenPw-2026`、`OwnerTest-2026`），非真实用户密码。

## 5. 已知局限与诚实声明

1. `/P` 权限位为建议性（advisory）：Adobe Acrobat、新版 WPS、Chrome/Edge 等合规阅读器在执行编辑/复制/批注/提取等操作时会要求 owner 密码；但忽略权限的编辑器、部分手机 App 或专业工具可能绕过，“另存为”通常不受 `/P` 限制。离线单文件工具无法实现 DRM 级强制。
2. 随机权限密码模式下**打开与打印免密**：任何拿到文件者均可查看/打印（内容仍由 AES-256 加密，空 user 密码由阅读器自动派生密钥解密）；owner 密码仅用于在合规阅读器中解除编辑限制。
3. 随机 owner 密码不记录：若不主动导出 CSV，用户自己也无法在标准阅读器中解除编辑限制（但不影响打开与打印）。
4. 水印烧录在页面像素，可阻止普通文本选择，但不能阻止 OCR、截图、打印为 PDF、提取页面图像或图像编辑。
5. 加密库 `@pdfsmaller/pdf-encrypt@1.2.0` 基础掩码强制 fill-forms/accessibility 位、后 4 个权限常量相对标准位偏移 2；图片型 PDF 无表单字段，实际风险低，列入 v1.20 评估。
6. permissions 模式详情加密状态仍复用“已加密（AES-256 打开密码）”文案（v1.16 既有，permissions 实为空 user）；本版仅为 random 新增专用文案，permissions 文案统一顺延 v1.20。

## 6. 复现命令

```bash
# 静态检查（14 块 node --check + 外链）
python3 upgrade-versions/versions/v1.18.0/static-check.py   # 对当前工作主文件执行

# 专项 E2E（需 Chromium + pypdf + pikepdf + reportlab）
python3 /tmp/v119-build/e2e-v119-random-owner.py

# 回归（副本位于 /tmp/v119-build/regression/，输出 /tmp/v119-build/regression-out-*.txt）
python3 /tmp/v119-build/regression/e2e-v116.py
python3 /tmp/v119-build/regression/e2e-v116-edge.py
python3 /tmp/v119-build/regression/regression-smoke_test.py
```

## 7. 结论

v1.19.0 专项 38/38、v1.16 回归 34/34、edge 4/4、smoke 通过、静态检查全绿、零外部请求、密码零持久化（除用户主动导出的明文 CSV）。random 模式已修正为“打开/打印免密 + 随机所有者密码限制编辑等操作”，符合用户本次明确需求；open-password 与 permissions 模式行为保持不变。
