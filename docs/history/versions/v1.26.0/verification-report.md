# v1.26.0 验证报告（verification-report）

- 版本：v1.26.0（第二周期第 5 次定时触发，cycle-local=5 / trigger_number=12，2026-12-10）
- 被测文件：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 最终 SHA-256：`640264ab538a68fbd1abafc0f71ad734d1d787e7a313b0cd991a93bc19c0af23`，3,488,595 字节
- 基线：v1.25.0 `7583c137a0dfc2def72896268980a983855e8f04e380424928ad19e7ba9f18bb`（3,464,748 B）
- 测试环境：云端 vm（Linux），Node v22.23.4、Python 3.12.11、Playwright + Chromium（`/usr/local/bin/chromium`，headless，`--no-sandbox --disable-dev-shm-usage`，显式 executable_path）；reportlab/pypdf/pikepdf 可用。

## 1. 静态检查（PASS）

命令：`python3 /tmp/v126-build/static-check.py`（归档副本 `upgrade-versions/versions/v1.26.0/static-check.py`，完整输出 `static-check-output.txt`）

结果摘要：

- 14 个内联 `<script>` 块全部 `node --check` 通过（block_00..block_13）。
- HTMLParser 真实标签外部引用：**0**（无 http(s) script/link；tag counts script=14、link=1）。
- 关键符号：**77 个全部存在**（v1.24/v1.25 回归保护符号 + v1.26 五方案符号：`processFileItemWithAutoRetry` 手动重试调用、`collectEnvChecks/openEnvCheck/closeEnvCheck` 与 `#envCheck*`、`exportRunHistory/importHistoryFile/normalizeHistoryRecord` 与 `#historyInput`、`acquire/release/syncScreenWakeLock` 与 `navigator.wakeLock.request('screen')`、`getDetailNavItems/updateDetailNav/navigateDetail` 与 `#detailPrev/Next/NavLabel`）。
- 版本号：`v1.26.0` 出现 13 处；残留 `v1.25.0`=0、`v1.24.0`=0、`v1.23.0`=1（CSS 历史注释，符合预期）、`v1.22.0`=0。
- i18n 门禁：`zh=517 en=517` 键集合一致；引用 `html=234 tr=185 I18n.t=22 total=429`，**missing=0**；动态前缀 `preflight.` 白名单由 6 个字典键支撑；动态/变量 tr() 调用 13 处（仅提示，不判失败）。
- 结构断言：`#envCheckModal`、`#historyInput`、`#detailPrevBtn`、`#envCheckList` 均存在；v1.25 既有 `#failureSummary`、`#cameraInput`、nas-help details、metadata details、wmText 均保留。

## 2. 专项 E2E（39/39 PASS）

脚本：`e2e-v126-retry-history-wakelock-env-detailnav.py`（归档于版本目录，完整输出 `e2e-v126-output.txt`）。
命令：`python3 e2e-v126-retry-history-wakelock-env-detailnav.py`，退出码 0。

| 组 | 用例数 | 结果 | 关键证据 |
|---|---|---|---|
| V 版本/离线 | 3 | PASS | `#appVersion=v1.26.0`；零外部 http(s) 请求；无 pageerror |
| C 手动重试（开关关） | 2 | PASS | 默认关闭时手动重试确定性失败，详情 `#detailAutoRetries` 显示“无”（单次，不额外重试）；无 pageerror |
| C 手动重试（开关开） | 2 | PASS | 开启后手动重试最多 3 次，详情 `autoRetries=2`；重试耗时 2.3s（含 600+1200ms 退避，≥1.4s 阈值）；无 pageerror |
| B 历史导出/导入 | 8 | PASS | 导出 download JSON 含 `kind=run-history`/`app`、2 条记录且全文无 password；导入 2 条（h1 重复覆盖 + h3 新增）合并去重后 3 条并持久化 localStorage；损坏 JSON 提示“解析失败”且历史仍 3 条；`{"history":[]}` 提示“没有可导入”；无 pageerror |
| S 屏幕常亮 | 4 | PASS | mock `navigator.wakeLock` 时生成期间调用 `request:screen`、结束调用 `release`；不支持环境静默降级、成功生成 1 个结果且无 pageerror |
| E 环境自检（file://） | 5 | PASS | 面板渲染 11 个检测项；安全上下文项 `is-ok`；≥5 个 ok；关闭按钮与 Esc 均隐藏弹窗；无 pageerror |
| E 环境自检（非 loopback http） | 2 | PASS | 动态探测非 loopback IPv4（本轮 169.254.115.97）经 `python3 -m http.server` 托管，安全上下文项 `is-warn`；无 pageerror |
| W 详情前后导航 | 7 | PASS | 3 条结果首条 `1/3`、prev 禁用；next 到 `2/3` 且源文件名变化；ArrowRight 到 `3/3` 且 next 禁用；ArrowLeft 回 `2/3`；prev 回首条禁用；Esc 关闭；无 pageerror |
| Y 新增文案双语 | 4 | PASS | en 下 `Environment check`/`Runtime environment check`/`Export history` 非 key 原文；zh 下“环境自检”；详情导航文案由 W 组覆盖 |

首轮 30/34，4 个 FAIL 经定位均为**测试脚本缺陷**（失败行详情按钮后代选择器关系、`wait_for_selector([hidden])` 默认等 visible、C-on 主流程时序未隔离），修复后 39/39；产品代码未因 E2E 失败而改动。

## 3. 全量回归（7 脚本全部 EXIT=0）

回归脚本复制自 `upgrade-versions/versions/v1.25.0/regression/scripts/` 与 v1.25 专项，仅在 `/tmp/v126-regression/` 副本适配版本断言（v1.25.0→v1.26.0）与输出目录，未改动历史归档目录；加密夹具 `/tmp/pdf-encrypt-check/sample-text.pdf` 跨天丢失后用 reportlab 重建（仅测试夹具）。

| 脚本 | 结果 |
|---|---|
| regression-smoke-v121.py | `SMOKE_TEST_PASSED` |
| e2e-v116-edge.py | 4/4 passed |
| e2e-v116.py（v1.16 加密主回归） | 34/34 passed |
| e2e-v119-random-owner.py（random owner 语义） | 38/38 passed |
| e2e-v120-permissions-refactor.py（权限模型重构） | 41/41 passed |
| e2e-v124.py（页范围/元数据/体检/异常兜底/ZIP 排序） | 32/32 passed |
| e2e-v125-nas-failure-camera-i18n.py（v1.25 专项） | 31/31 passed |

合计 180 项计数断言全过（另加 smoke 冒烟通过）。日志中的 `BrokenPipeError` 为本机 http.server 在浏览器取消请求时的服务端噪音（v1.25 同样存在），对应脚本 EXIT=0、断言全过，不影响结论。

## 4. 安全与约束确认

- 单文件 HTML、原生 JS、CSS/JS/图标内联、file:// 双击可用、默认零外部网络依赖、文件不上传；未引入服务端/账号/付费 API/构建步骤。
- C 复用既有自动重试与协作式取消，未改 AES-256/权限位/随机 owner 底层（v1.16/v1.19/v1.20 回归全过）；B 历史导出仅摘要、不含密码/文件内容，导入为 JSON 数据不执行代码；E 只读检测、存储探针写后即删、不读文件内容/密码/Cookie；S 不持久化、不申请敏感权限。
- 未创建/修改定时任务、未 git push、未生产/公开发布、未删除用户原始文件、未支付、未改凭据、未对外发送；日志/报告/README/run-log 不含密码/Cookie/token。
- 未登录 NAS；NAS 三问题与本定时版本解耦，仍待用户授权。

## 5. 已知限制与未覆盖项

- headless Chromium 无真实 Screen Wake Lock 硬件：S 以 `add_init_script` mock 验证 request/release 调用时序，并以不支持环境验证静默降级生成成功；真机移动浏览器的常亮行为需用户在手机上复验。
- E 面板非 loopback http 对照使用动态探测的本机非 loopback IPv4（不硬编码）；不同浏览器对 `navigator.wakeLock`/Notification/Clipboard 的支持差异由面板逐项状态提示。
- M 协作式取消确定性 pending 慢夹具 E2E 继续顺延 v1.27（本轮 smoke 取消段已覆盖）；N/X/H/L/A/F/D/V 落选理由见 upgrade-plan.md。
- 本地 Windows F 盘备份：**success（5/5）**。MYREMOTEPC（PowerShell 7.6.4）`Invoke-WebRequest` 下载至 `F:\我的小程序\pdf-watermark-tool`，`Get-FileHash -Algorithm SHA256` 与字节数比对一致：HTML 3,488,595 B/`640264ab…`、README 12,596 B/`dae0b409…`（下载时点快照）、verification-report 7,960 B/`528a7a3f…`、implementation-notes 13,141 B/`47b8e6fc…`、manifest 1,210 B/`29426569…`；报告类置于 `v1.26.0-reports\`。云端 README 回填后最终 SHA 与快照说明见 run-log.json 当次 run 的 `local_backup`。

## 6. 回滚方式

- 云端：`cp upgrade-versions/versions/v1.25.0/../../pdf-watermark-tool_v1.25.0.html pdf-watermark-tool.html`（即项目根 `pdf-watermark-tool_v1.25.0.html`，SHA `7583c137…`）覆盖工作主文件；或从 `upgrade-versions/versions/v1.26.0/code-snapshot.tar.gz` 之外的 v1.25 版本目录/快照恢复。
- 本地 F 盘：使用 `F:\我的小程序\pdf-watermark-tool\pdf-watermark-tool_v1.25.0.html` 回滚。
- 数据：B 导入仅写入既有 `wb-image-pdf-run-history-v1` 键（字段为超集），旧版可正常读取；无服务端/数据库迁移，无需数据回滚。
