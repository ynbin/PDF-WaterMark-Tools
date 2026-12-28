# readme-（v1.26.0）

> 本文件为 **v1.26.0** 版本专属 README，按 2026-12-01 第四次修改要求，同时保存于项目根目录与版本目录（文件名严格使用全角括号 `readme-（v1.26.0）.md`）。

## 一、版本基本信息

| 项 | 内容 |
|---|---|
| 版本号 | **v1.26.0**（MINOR，向后兼容，语义化版本递增） |
| 触发类型 | **定时触发**（非手动试运行，不计入手动试运行标注） |
| 触发次序 | 第二个 7 天周期第 **5** 次定时触发（cycle-local=5，全局 trigger_number=12） |
| 触发时间 | 2026-12-10 23:00 窗口，实际 23:05 启动（Asia/Shanghai） |
| 基线版本 | v1.25.0（`pdf-watermark-tool_v1.25.0.html`，SHA-256 `7583c137a0dfc2def72896268980a983855e8f04e380424928ad19e7ba9f18bb`，3,464,748 B） |
| 版本主题 | 批量重试一致性、浏览器环境自检、运行历史备份、移动生成常亮与结果详情导航增强包 |
| 最终 HTML | `pdf-watermark-tool_v1.26.0.html`（项目根目录），与工作主文件 `pdf-watermark-tool.html` 同 SHA-256 |
| HTML SHA-256 | `640264ab538a68fbd1abafc0f71ad734d1d787e7a313b0cd991a93bc19c0af23` |
| HTML 字节数 | 3,488,595 B |
| 版本目录 | `upgrade-versions/versions/v1.26.0/` |
| 归档快照 | `upgrade-versions/versions/v1.26.0/code-snapshot.tar.gz`（无 Git，使用 version_store snapshot） |

## 二、候选创意发散与最终入选（14 个候选 → 最优 5 个）

本轮共发散 **14 个互不重复候选**，覆盖实用功能、体验/创意效率、健壮性/可测试性/可维护性、数据可移植、移动体验、无障碍与测试债等类型；按统一权重评分（用户价值 25、可行性 20、低回归风险 15、低维护成本 10、可测试性 10、安全合规 10、易回滚 5、工作量收益 5；风险/成本/难度类按越低越好计分）。

### 最终入选 5 个方案（按总分排序，在本版本内组合实施）

| 排序 | 方案 | 总分 | 入选理由 |
|---|---|---|---|
| 1 | **C 手动重试失败项接入自动重试**（复用 `processFileItemWithAutoRetry`，开关默认行为不变） | **92** | 补齐主流程与手动重试的一致性缺口；开关关时 `maxAttempts=1` 与原单次调用逐位等价，回归风险极低；复用成熟退避/取消/历史逻辑，可测性强。 |
| 2 | **E 浏览器运行环境自检/兼容性诊断面板**（纯只读、零上传，11 项检测） | **89** | 提升 NAS 受限 http 环境与移动端的自助排障能力；只读、不读文件内容/密码、不发网络请求，安全合规与回滚成本低；file:// 与非 loopback http 双环境均可 E2E 验证。 |
| 3 | **B 运行历史 JSON 导出/导入备份**（合并去重、上限 20、不覆盖当前） | **88** | 运行数据可移植/可备份；历史记录仅摘要、不含密码；导入为 JSON 数据合并、不执行代码，白名单规范化，安全可控。 |
| 4 | **S 生成期间屏幕常亮 Screen Wake Lock**（特性检测 + 静默降级 + 结束释放） | **84** | 移动生成防息屏的高频体验点；纯前端、不持久化、不申请敏感权限；不支持环境静默降级，主流程不受影响。 |
| 5 | **W 结果详情上一条/下一条导航**（按钮 + 键盘 ←/→，边界禁用） | **83** | 批量结果浏览效率；纯 UI 导航、不触碰数据与生成核心；按钮与键盘双通道、边界不循环，易测易回滚。 |

### 落选候选（评分与理由，详见 upgrade-plan.md）

N 配置导入预览校验 75（触碰 applyConfig 核心、改交互，第一替补，顺延）；X 队列批量清理 74（触碰队列状态、误删失败源风险）；H 焦点环/无障碍包 74（审计已具备、增量过小，避免凑数）；L safeStorage 收口 73（触碰启动回填，顺延）；A PDF 负载预检 72（触碰 addFiles 异步解析）；M 取消慢夹具 E2E 72（独立夹具稳定性风险，smoke 已覆盖，顺延 v1.27）；D 纸张安全区 69（触碰栅格化/绘制核心）；V 多层水印 68（同触碰绘制核心、范围失控）；F ZIP 打包进度 64（改异步打包有下载时序回归风险）。

> 第一替补为 N（75 分）：若入选方案实施中确认无法安全完成，按评分顺位替换并在 upgrade-plan.md、verification-report.md 记录原因、评分与影响。本轮 5 个入选方案均安全完成，未触发替换。

## 三、关键功能与改动

1. **C 手动重试接入自动重试**：`retryFailed()` 循环内唯一一处 `processFileItem(...)` 替换为 `processFileItemWithAutoRetry(...)`，参数完全一致；`#autoRetryFailed` 默认关闭，关闭时等价单次，开启时最多 3 次、退避 600/1200ms，复用协作式取消，`autoRetries` 写入结果并在详情展示。
2. **E 浏览器环境自检面板**：配置行新增「环境自检」按钮与 `#envCheckModal` 弹窗；`collectEnvChecks()` 只读检测安全上下文、WebCrypto、localStorage 探针（写后即删）、剪贴板、Wake Lock、Notification、pdfjsLib、OfflineDL、基础 API、运行环境、网络与隐私声明共 11 项；DOM API 渲染、状态色复用既有变量；支持关闭按钮/遮罩/Esc，纳入焦点陷阱，每次打开重新检测。
3. **B 运行历史 JSON 导出/导入**：历史面板新增导出/导入按钮与隐藏 `#historyInput`；导出 `{app,kind:'run-history',schema:1,exportedAt,history}` 复用 `downloadTextFile`，仅摘要、不含密码；导入兼容数组或 `{history:[]}`，`normalizeHistoryRecord` 白名单规范化，按 id 合并去重（同 id 导入覆盖）、倒序、上限 20、持久化并重渲染；损坏 JSON/空数组均有友好提示且不破坏当前历史。
4. **S 生成期屏幕常亮**：新增 `wakeLockSentinel` 与 `acquire/release/syncScreenWakeLock`；`updateRunState()` 末尾统一接入，generate/retryFailed 两条路径开始获取、结束/取消/失败释放；`visibilitychange` 回到前台且运行中时重获；不支持环境静默降级。
5. **W 结果详情前后导航**：详情弹窗新增 `#detailPrevBtn/#detailNavLabel/#detailNextBtn`；`getDetailNavItems()` 取有效结果序列，`updateDetailNav()` 按当前 uid 定位并更新 `i/total` 与边界禁用（不循环），`navigateDetail()` 越界直接返回；详情弹窗可见时 ArrowLeft/Right 导航，Esc 关闭沿用既有分支。
6. **界面与国际化**：新增少量 CSS（历史头部换行、详情导航、自检状态色、移动端适配），全部使用既有 CSS 变量、深色模式自适应；zh/en 各新增 45 个键（472→517），键集合一致，新增可见文案全部走 `tr()`/`data-i18n`。
7. **版本标识**：主文件版本号滚动至 v1.26.0（最终 13 处，残留 v1.25.0=0；v1.23.0 仅保留 1 处 CSS 历史注释）。

## 四、验证命令与真实结果摘要

测试环境：云端 vm（Linux），Node v22.23.4、Python 3.12.11、Playwright + Chromium（headless，`--no-sandbox --disable-dev-shm-usage`，显式 executable_path）。

1. **静态检查（PASS）**：`python3 static-check.py`
   - 14 个内联 script 块 `node --check` 全过；真实标签零外部 http(s) 引用；77 个关键符号齐全；版本断言正确；i18n zh=en=517、429 处引用 missing=0，`preflight.` 动态前缀白名单 6 键支撑。
2. **专项 E2E（39/39 PASS）**：`python3 e2e-v126-retry-history-wakelock-env-detailnav.py`
   - V 版本/离线 3、C 手动重试 4（关=无额外重试；开=autoRetries=2、退避约 2.3s）、B 历史导出导入 8（导出 kind=run-history 且无 password、合并去重 2+2-1=3、损坏 JSON 友好报错不破坏、空数组提示）、S 常亮 4（mock 下 request/release 时序、不支持环境静默降级生成成功）、E 自检 7（file:// 11 项且安全上下文 ok、非 loopback http 安全上下文 warn、关闭/Esc）、W 详情导航 7（1/3→3/3、边界禁用、按钮与 ArrowLeft/Right、Esc）、Y 双语 4。
3. **全量回归（7 脚本全部 EXIT=0）**：`bash regression/run-all.sh`
   - smoke `SMOKE_TEST_PASSED`；edge 4/4；v1.16 34/34；v1.19 38/38；v1.20 41/41；v1.24 32/32；v1.25 31/31。

> 实施偏差如实记录：一次性补丁脚本 `apply-v126-1-html.py` 的通用替换函数断言命中 11 处但 `replace` 上限为 1，导致版本号仅替换 1 处，经 `fix-v126-version.py` 全局补换剩余 10 处后静态检查 PASS（最终产品文件正确，缺陷仅在补丁脚本）。专项 E2E 首轮 30/34，4 个 FAIL 均为测试脚本选择器/等待语义/时序问题，修复后 39/39，产品代码未因 E2E 失败改动。详见 `implementation-notes.md` 与 `verification-report.md`。

## 五、保存路径

- 工作主文件（最新成功版）：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 版本化 HTML：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool_v1.26.0.html`
- 版本目录：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.26.0/`（含 upgrade-plan.md、implementation-notes.md、verification-report.md、manifest.json、本 README、static-check 与输出、专项 E2E 与输出、evidence/ 补丁脚本、regression/ 回归脚本与日志、code-snapshot.tar.gz）
- 本 README 双写：项目根目录 `readme-（v1.26.0）.md` 与版本目录 `upgrade-versions/versions/v1.26.0/readme-（v1.26.0）.md`。

## 六、回滚方式

- 云端：用项目根 `pdf-watermark-tool_v1.25.0.html`（SHA-256 `7583c137a0dfc2def72896268980a983855e8f04e380424928ad19e7ba9f18bb`）覆盖工作主文件 `pdf-watermark-tool.html` 即可回到 v1.25.0；也可从 `upgrade-versions/versions/v1.25.0/` 版本目录/快照恢复。
- 本地 F 盘：使用 `F:\我的小程序\pdf-watermark-tool\pdf-watermark-tool_v1.25.0.html` 回滚（若已备份）。
- 数据：B 导入仅写入既有 `wb-image-pdf-run-history-v1` 键（字段为超集），旧版可正常读取；无服务端/数据库迁移，无需数据回滚。

## 七、已知问题 / 遗留限制

- headless Chromium 无真实 Screen Wake Lock 硬件，S 以 mock 验证调用时序与静默降级路径；真机移动浏览器常亮行为建议用户在手机上复验。
- E 面板非 loopback http 对照使用动态探测的本机非 loopback IPv4（不硬编码）；各浏览器对 Wake Lock/Notification/Clipboard 支持差异由面板逐项状态提示。
- M 协作式取消确定性 pending 慢夹具 E2E 继续顺延 v1.27（本轮 smoke 取消段已覆盖）；N/X/H/L/A/F/D/V 落选理由见 upgrade-plan.md。
- NAS 端三问题（应用中心无卸载入口、网页选文件显示客户端目录、NAS 上生成 PDF 失败）仍待用户授权后处理；本轮未登录 NAS，与本定时版本解耦。v1.25 已在离线 HTML 内落地的前端修复（非安全上下文加密自动降级、NAS/SMB/File Station 取文件引导）属纯前端改动，不纳入定时归档。

## 八、离线单文件与文件不上传约束确认

- 本版本保持**单文件 HTML**、原生 JS、CSS/JS/图标全部内联，`file://` 双击可用，默认**零外部网络依赖**（静态检查真实标签零外部 http(s) 引用），**文件不上传**；未引入服务端、账号、付费 API 或构建步骤。
- C 复用既有自动重试与协作式取消，未改 AES-256/权限位/随机 owner 密码底层；B 历史导出仅摘要、不含密码/文件内容，导入为 JSON 数据不执行代码；E 只读检测、存储探针写后即删、不读文件内容/密码/Cookie/token；S 不持久化、不申请敏感权限。
- 未创建/修改定时任务、未 git push、未生产/公开发布、未删除用户原始文件、未支付、未改凭据、未对外发送消息；日志/报告/README/run-log 不含密码、Cookie 或 token。

## 九、本地 Windows（F 盘）备份状态

- 目标目录：`F:\我的小程序\pdf-watermark-tool`（扁平存放 HTML 与本 README，报告类置于 `v1.26.0-reports\` 子目录）。
- 状态：**success（5/5 下载并校验一致）**。云端归档完成后切换本地 Windows（MYREMOTEPC，PowerShell 7.6.4），通过 `Invoke-WebRequest` 下载，并用 `Get-FileHash -Algorithm SHA256` 与云端 `sha256sum`/字节数逐一比对，全部一致。

| F 盘文件 | 字节数 | SHA-256 |
|---|---:|---|
| `pdf-watermark-tool_v1.26.0.html` | 3,488,595 | `640264ab538a68fbd1abafc0f71ad734d1d787e7a313b0cd991a93bc19c0af23` |
| `readme-（v1.26.0）.md`（下载校验时点快照） | 12,596 | `dae0b409900da14e32d7afa334dbe281a1ee068f782f9e52cd2b8ba344437645` |
| `v1.26.0-reports/verification-report.md` | 7,960 | `528a7a3feb52247b25e97f9b229fe118300ecc90fba0c93b9ee710e10fb4657d` |
| `v1.26.0-reports/implementation-notes.md` | 13,141 | `47b8e6fc325c9ad351baf81dd3434319d1819258a331113872a198a55e653b17` |
| `v1.26.0-reports/manifest.json` | 1,210 | `294265694b6b0975089f22b6ec75a66d822007cc4afe9e6593b8b8bfcca979c3` |

- 说明：F 盘 `readme-（v1.26.0）.md` 为下载校验时点快照（SHA `dae0b409…`，12,596 B）；云端版本 README 在备份校验通过后回填本小节（`local_backup.status=success`），回填后云端最终 README 的 SHA-256 以 `upgrade-versions/run-log.json` 当次 run 的 `cloud_readme_final_sha256` 为准；按“同版本哈希不一致不得覆盖”规则未回写 F 盘。本地备份为副本，不替代云端版本目录与 code-snapshot.tar.gz；回滚优先使用云端版本目录、根目录版本化 HTML 或 F 盘对应版本 HTML。
