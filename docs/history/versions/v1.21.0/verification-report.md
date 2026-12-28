# 验证报告：v1.21.0 默认随机加密 + 生成后导出强提示

- 项目：图片型PDF水印工具_离线版（单文件离线 HTML）
- 基线：v1.20.0 `53bded0c44d3bb2d48ef8e042efe19fe64f7c9516a584d9438945f1577f0f5c8`（3,405,808 B）
- 产物：v1.21.0 `9c30a5aae1841a233f01d876a8020239fd60fb0caf7c152fbf8aac28182d1f49`（3,406,958 B）
- 日期：2026-12-06（Asia/Shanghai）
- 测试环境（本会话云主机 vm）：Node v22.23.4、Python 3.12.11、pypdf 5.9.0、pikepdf 10.5.1、Playwright Python、Chromium `/usr/local/bin/chromium`（headless `--no-sandbox --disable-dev-shm-usage`）、reportlab 4.4.1。

## 1. 静态检查

复用 v1.20 `static-check.py`（HTMLParser 提取全部内联 `<script>` 块逐块 `node --check`，并统计外部 http(s) script/link）：

```
inline script blocks: 14
external http script tags: 0; external http link tags: 0
sha256: 9c30a5aae1841a233f01d876a8020239fd60fb0caf7c152fbf8aac28182d1f49
bytes: 3406958
```

14 个内联脚本块全部 `node --check` 通过，零外部引用，符合离线单文件约束。

## 2. 新增专项 E2E：`e2e-v121-default-random-hint.py`（17/17 PASS）

首次加载默认值、默认生成、完成强提示、CSV 导出、模式切换与无错误/无外链：

| 用例 | 结果 | 关键证据 |
|---|---|---|
| T1-default-mode-random | PASS | `#pdfSecurityMode.value === 'random'` |
| T1-random-field-visible | PASS | `#randomPwField` 初始可见（hidden=false） |
| T1-none-option-not-selected | PASS | `option[value=none].selected === false` |
| T1-random-option-selected | PASS | `option[value=random].selected === true` |
| T1-version-v121 | PASS | `#appVersion === v1.21.0` |
| T2-no-auto-download-on-generate | PASS | 生成过程 `downloads=[]`（不自动下载 CSV） |
| T2-default-random-pdf-encrypted | PASS | 默认生成 PDF `is_encrypted === true` |
| T2-default-random-empty-user-code1 | PASS | 空密码 `decrypt('') === 1`（打开/打印免密） |
| T3-hint-visible-with-count-and-export | PASS | `#randomExportHint` 可见，文案含数量「1」与「导出」引导 |
| T3-export-btn-visible | PASS | `#exportRandomPwBtn` 可见 |
| T3-export-btn-enabled-blob | PASS | 完成态按钮 `href` 为 `blob:` 且 `aria-disabled!='true'` |
| T4-csv-has-owner-pw-column | PASS | CSV 表头含「所有者权限密码」 |
| T4-csv-has-sha-column | PASS | CSV 表头含「SHA-256指纹」 |
| T4-csv-has-header-plus-one-row | PASS | 去空行后恰为表头 + 1 数据行（lines=2） |
| T5-switch-none-hides-random-field | PASS | 切到 none 后 `#randomPwField` 隐藏 |
| T6-no-external-request | PASS | 无 http/https 外部请求 |
| T6-no-pageerror | PASS | 无页面脚本错误 |

说明：T2 显式监听 `download` 事件，确认从点击生成到结果链接出现期间**不触发任何下载**，落实「强提示而非自动导出」；T4 点击导出按钮才经 `expect_download` 下载 CSV，证明既有导出管线未被破坏。

## 3. 全量回归（/tmp 副本，历史归档脚本未改动）

| 套件 | 结果 | 说明 |
|---|---|---|
| v1.20 专项 `e2e-v120-permissions-refactor.py` | **41/41 PASS** | permissions 三组 /P 矩阵、空 user/owner/错误密码、AES-256 V5/R6、详情三态、localStorage 无密码、零外链、无 pageerror |
| v1.19 专项 `e2e-v119-random-owner.py` | **38/38 PASS** | random 空 user 免密 + owner=2、错误=0、仅打印权限、拒绝修改/提取/批注/组装、AES-256、CSV 表头 |
| v1.16 主回归 `e2e-v116.py` | **34/34 PASS** | 默认 none 管线（副本夹具显式选 none）、AES-256 打开密码、permissions、校验、SHA、CSV、ZIP、预览拦截 |
| 边界负向 `e2e-v116-edge.py` | **4/4 PASS** | 超长 UTF-8 密码拦截、加密失败不回退明文、状态提示、无未捕获 pageerror |
| 冒烟 `regression-smoke_test.py` | **SMOKE_TEST_PASSED** | 导入预检、生成、结果筛选/搜索、快捷键、移动端布局、协作式取消全流程 |

回归脚本与脱敏 output 归档于版本目录 `regression/`；适配脚本见 `evidence/adapt-regression.py`。

## 4. 测试适配与 smoke 取消段竞态说明

- v1.21 起默认模式变为 random，v1.16 Case1「默认不加密」与 smoke 基础生成不再依赖默认值：仅在 /tmp 副本中显式选择 none 以保持其原测试意图，**未修改 `upgrade-versions/` 下任何历史归档脚本**。
- smoke 取消段在当前环境曾稳定超时于「已停止」等待（10s）。经 `evidence/diag-cancel.py` 轮询状态时间线，并以 **v1.20 基线 HTML（`before-v121.html`，SHA `53bded0c…`）对照复现相同最终态**，确认与 v1.21 改动无关，属协作式取消用例在「3 个极小相同 PNG + 300ms 注入延迟」下的时序竞态（停止点击时首个文件已完成，取消未进入 `status.cancelled` 文案分支）。将 /tmp smoke 副本取消段注入延迟调整为 1200ms 后稳定通过；产品取消逻辑本版本未改动。

## 5. 密码安全与脱敏

- 专项与回归均不打印真实随机 owner 密码；E2E 仅校验加密级别、空密码解密返回码与 CSV 表头/行数。
- 含明文随机密码的 CSV/PDF 临时产物仅存 `/tmp/v121-build/e2e-default/`，不纳入版本归档；归档 output 均为脱敏文本。
- 加密模式与随机密码不写入 localStorage/本机存储；完成态强提示仅在当前页面内存引导导出，不自动下载。

## 6. 结论与回滚

- 静态检查、v1.21 专项 17/17 与五组回归（41/41、38/38、34/34、4/4、smoke PASS）全部通过，v1.21.0 达到交付标准。
- 回滚：用 `pdf-watermark-tool_v1.20.0.html`（SHA `53bded0c…`）覆盖主文件即可；补丁前基线留存 `/tmp/v121-build/before-v121.html`。
- 已知遗留：协作式取消的确定性慢文件夹具、`bindEvents`/`onParamChange` 拆分与 el/state 模块化继续顺延；默认 random 后未导出的 owner 密码不可找回（不影响打开/打印），已由完成强提示与手动 CSV 导出引导。
