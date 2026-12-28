# 验证报告：v1.25.0

- 版本：v1.25.0（第二周期第 4 次定时触发，cycle-local=4，全局 trigger_number=11）
- 触发日期：2026-12-09（Asia/Shanghai）23:00 窗口，23:12 启动。
- 基线：v1.24.0（SHA-256 `47b79fb944efe554c92e3fa2f0dc4184aac79049f3b1fe4e701e3259e745f15a`，3,452,077 字节）。
- 最终 HTML：`pdf-watermark-tool.html` / `pdf-watermark-tool_v1.25.0.html`，SHA-256 `7583c137a0dfc2def72896268980a983855e8f04e380424928ad19e7ba9f18bb`，3,464,748 字节。
- **结论：PASS（静态检查 + 专项 E2E 31/31 + 全量回归全部通过）。**

## 一、测试环境

- Node.js v22.23.4（`node --check` 语法检查）；Python 3.12.11（静态检查、E2E 驱动、reportlab/pypdf 校验）。
- Playwright + Chromium（`/usr/local/bin/chromium`，headless，`--no-sandbox --disable-dev-shm-usage`，显式 `executable_path`）；`file://` 直接打开单文件 HTML；A2 另用非 loopback `http://9.138.14.244:<动态端口>/pdf-watermark-tool.html` 托管复刻 NAS 明文 HTTP 非安全上下文。
- 测试夹具：reportlab 生成的 1 页/3 页 PDF、1×1 PNG（base64）、越界页范围失败用例；加密夹具 `/tmp/pdf-encrypt-check/sample-text.pdf` 跨天被清理后用 reportlab 重建等价单页样本（仅测试环境恢复，非产品改动）。

## 二、静态检查（含 Y 方案 i18n 门禁）

- 命令（项目根目录）：`python3 /tmp/v125-build/static-check.py`（归档为 `upgrade-versions/versions/v1.25.0/static-check.py`）。
- 证据：`static-check-output.txt`。
- 真实结果：
  - `inline script blocks: 14`，14 个内联 `<script>` 块全部 `node --check` 通过；
  - 标签计数 `{'script': 14, 'link': 1, 'textarea': 1, 'select': 12, 'label': 37, 'em': 13, 'details': 2}`；`external http(s) refs in real tags: 0`（唯一 `link` 为内联 data URI 图标）；
  - `symbol check done: 42 symbols`，v1.24 回归保护符号 + v1.25 五方案符号齐全；
  - `v1.25.0 occurrences: 11; residual v1.24.0: 0; residual v1.23.0: 1; residual v1.22.0: 0`（残留 1 处为刻意保留的 CSS 历史注释）；
  - 结构断言：`details nas-help present: True`、`failureSummary present: True`、`cameraInput present: True`；
  - **i18n 门禁（Y）**：`i18n keys: zh=472 en=472`（键集合完全一致）；`i18n references: html=227 tr=147 I18n.t=22 total=384; missing=0`；动态前缀 `preflight.` 由 6 个字典键支撑（clear/count/duplicate/empty/ignored/unsupported）；`dynamic/variable tr() calls (not statically checked): 13`（变量/拼接键不参与静态完整性，已在脚本注释说明）；
  - `=== STATIC CHECK PASS ===`。

## 三、专项 E2E（A/Z/C/S/Y）

- 命令（项目根目录）：`python3 /tmp/v125-build/e2e-v125-nas-failure-camera-i18n.py`（归档为版本目录同名脚本）。
- 证据：`e2e-v125-output.txt`。最终 **31/31 passed**，无 pageerror、无真实外部请求。

| 组 | 覆盖点 | 结果 |
|---|---|---|
| V 版本/离线 | `#appVersion==v1.25.0`、零外部 http(s) 请求、无 pageerror | 3/3 PASS |
| A1 file:// 安全上下文 | `isSecureContext=true`、`crypto.subtle` 可用；random 选项未禁用且默认选中；`#insecureContextHint` 隐藏（守卫不误伤） | 3/3 PASS |
| A2 非 loopback HTTP 降级 | `isSecureContext=false`、`crypto.subtle=false`；open-password/permissions/random 三选项均 disabled；自动切 `none`；提示条可见且含“不加密”；**不手动切 none 直接上传生成成功（ok=1 fail=0）**；无 pageerror | 6/6 PASS |
| Z NAS 引导 | `.nas-help-details` 存在；summary 含 NAS；展开后正文含 File Station、SMB、Public、NAS-IP；零外部请求 | 5/5 PASS |
| C 批次失败汇总 | 越界页范围稳定触发 `.result-fail`；`#failureSummary` 可见、`.failure-group`≥1 且组内含源文件名；一键复制剪贴板含 `v1.25.0`、源文件名与错误；成功批次 `#failureSummary` 隐藏 | 5/5 PASS |
| S 移动拍照 | 桌面 1280×800 `#chooseCameraBtn` computed display=`none`；移动 390×844+hasTouch 可见（flex）；`#cameraInput` 含 `capture="environment"`；点击触发 filechooser 并 setInputFiles PNG，文件列表 0→1 | 4/4 PASS |
| Y 双语文案 | 切 en 后拍照按钮=“Camera / Photos”、失败标题=“Batch failure summary”、NAS 摘要为英文且无 `nasHelp.` 裸键；切回 zh 显示“拍照 / 相册”“批次失败汇总” | 5/5 PASS |

> A2 真实复刻 NAS 明文 HTTP 场景：vm 以 `http.server` 绑定 0.0.0.0 动态端口，脚本动态探测可达的非 loopback IPv4（本轮 `9.138.14.244`），Chromium 对非 localhost 的 http 判定为非安全上下文；这正是 NAS `http://192.168.1.3:8766` 的浏览器环境。A2 生成成功证明问题③的前端根因（非安全上下文下 AES-256 依赖 `crypto.subtle` 失败）在本版被自动降级规避。

## 四、全量回归（/tmp 副本适配，未改历史归档）

- 适配方式：复制 v1.23.0/regression 的 5 个脚本到 `/tmp/v125-regression/`，仅把 smoke 版本断言 `v1.23.0→v1.25.0`、OUT 隔离到 `/tmp/v125-regression/out`；v1.16/v1.19/v1.20 无版本断言、HTML 绝对路径指向主文件直接运行。另复制 v1.24 专项到 `/tmp/v125-regression/e2e-v124.py` 并把脚本内版本断言改 v1.25.0、OUT 隔离。**未修改 `upgrade-versions/versions/` 下任何历史版本目录。**
- 证据：`regression/` 目录下 6 个输出文件。

| 回归脚本 | 覆盖范围 | 真实结果 |
|---|---|---|
| regression-smoke-v121.py | 导入/生成/筛选/键盘/移动/协作式取消等主流程（含 1200ms 慢夹具取消段） | `SMOKE_TEST_PASSED`（退出码 0） |
| e2e-v116-edge.py | 超长 UTF-8 密码拦截、加密失败不回退明文、失败状态展示、无 pageerror | `total=4 passed=4 failed=0` |
| e2e-v116.py | 默认回归、AES-256 打开密码、权限声明、校验、指纹、CSV、ZIP、预览拦截 | `total=34 passed=34 failed=0` |
| e2e-v119-random-owner.py | random 模式“打开/打印免密 + 随机所有者密码限制编辑”、CSV 表头/数据、权限位 | `total=38 passed=38 failed=0` |
| e2e-v120-permissions-refactor.py | 加密选项收敛、permissions 详情文案、`/P` 位矩阵、无权限/有权限分支 | `total=41 passed=41 failed=0` |
| e2e-v124.py（v1.24 专项复刻） | 页面范围/元数据/体检定位/全局异常/ZIP 排序五方案 | `32/32 passed` |

- edge/v116/v119/v120 合计 **117 项断言全部通过**，smoke 与 v1.24 专项全部通过；A 方案触碰加密启动与生成分支后，v1.16/v1.19/v1.20 加密底层无回归。

## 五、离线、安全与隐私核查

- 单文件 HTML、原生 JS，CSS/JS/图标均内联；`file://` 双击可用；静态检查真实标签外部 http(s) 引用为 0，专项 E2E 全程无外部请求（A2 的 http 仅为本地测试服务器托管同一离线文件，不访问外网）。
- 文件不上传：所有处理在浏览器本地完成；本版新增偏好（若有）仅存本机 localStorage，A 守卫不写回加密模式偏好。
- A 降级仅在浏览器客观不支持 WebCrypto 的非安全上下文触发，不删除/弱化安全上下文加密能力；不新增密码持久化；E2E 显式 none 或安全上下文夹具，未打印真实随机密码。
- C 聚合诊断仅含版本/时间/序号/源文件/输出名/错误信息，不读取 `randomPwStore`、不含文件内容/密码/Cookie/token。
- Z 仅静态引导，不发起网络请求、不内置 NAS 凭据。
- 未改动 AES-256/权限位/随机 owner 密码底层；未执行 git push、生产/公开发布、删除用户数据、支付、凭据修改或对外发送。

## 六、复现命令清单（项目根目录）

```bash
# 1) 静态检查（含 i18n 门禁）
python3 upgrade-versions/versions/v1.25.0/static-check.py
# 2) v1.25 专项 E2E（Playwright + Chromium；A2 自动起本地 http 并探测非 loopback IP）
python3 upgrade-versions/versions/v1.25.0/e2e-v125-nas-failure-camera-i18n.py
# 3) 全量回归（脚本为 /tmp 适配副本，历史归档未改）
python3 /tmp/v125-regression/regression-smoke-v121.py
python3 /tmp/v125-regression/e2e-v116-edge.py
python3 /tmp/v125-regression/e2e-v116.py
python3 /tmp/v125-regression/e2e-v119-random-owner.py
python3 /tmp/v125-regression/e2e-v120-permissions-refactor.py
python3 /tmp/v125-regression/e2e-v124.py
```

## 七、已知限制与遗留

- NAS 人工排查支线与本定时主线解耦：问题②根治（pdfwm-httpd 只读 NAS 目录 API + 前端 NAS 选择器，需重打包/部署授权）、问题③在真实 NAS `http://192.168.1.3:8766` 的线上复验仍待用户授权与反馈；本版 A/Z 为离线 HTML 前端修复与引导，未登录 NAS、未重打包。
- B/M 协作式取消确定性 pending 慢夹具 E2E 继续顺延 v1.26（本轮 smoke 取消段已稳定覆盖）。
- L 存储可用性探测/裸写加固、J 整包配置方案库、H 焦点环、T 密码显隐、D 纸张安全区、V 多层水印经评分落选（见 upgrade-plan.md）。
- 本地 Windows F 盘备份结果以 `run-log.json` 当次 `local_backup` 字段为准（云端归档完成后执行并哈希校验）。
