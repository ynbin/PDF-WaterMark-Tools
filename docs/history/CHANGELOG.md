# 更新日志

## v1.28.0 - 2026-12-12

- 【C 水印文字实时字数 + 超长预警】`#wmText` 下方新增 `#wmTextCount`（`aria-live`）与 `#wmTextWarn`；新增 `WM_TEXT_SOFT_LIMIT=60` 与 `updateWmTextCount()`，输入即显示 `n/120 字`，超过 60 字计数高亮并提示斜向平铺可能溢出；接入 `onParamChange()`、`applyWmSettings()` 恢复赋值与初始化；纯本地长度计算，不触碰绘制核心与持久化。
- 【B 结果详情弹窗内下载】详情弹窗 `</dl>` 后新增 `#detailDownloadBtn`（`<a download>`）；`populateResultDetail()` 对 `item.ok && item.blobUrl` 显示并写 `href=blob:` 与 `safeDownloadName(item.name)`，失败/跳过项隐藏并移除 href；复用原生下载，不新增 click 处理器，与行内下载一致。
- 【A 生成完成自动定位 + 焦点管理】`#results` 增加 `tabindex="-1"` 与 `results.sectionAria`；新增 `prefersReducedMotion()`/`scrollResultsIntoView()`，主生成流程 `renderResults()` 后滚动到结果区（reduced-motion 时即时），仅当焦点在 body/运行按钮时聚焦结果区，避免抢占输入焦点；仅接入 `generate()`，未改 `retryFailed`。
- 【D prefers-reduced-motion 动效降级】`</style>` 前新增全局媒体查询块（动画/过渡时长压至 .001ms、iteration-count=1、scroll-behavior:auto），JS 滚动行为复用同一系统偏好；纯 CSS/只读偏好，不影响功能布局。
- 【E 运行历史状态筛选 + 关键词搜索】历史面板新增 `#historyFilter`（全部/成功/失败/取消）与 `#historySearch`；新增 `historyStatusOf()`/`getFilteredHistory()`，`renderRunHistory()` 改用过滤结果并渲染 `history.filterEmpty` 空态，`bindEvents()` 绑定 change/input；筛选为会话状态（`state.historyFilter/historyQuery`），不新增 localStorage 键，不影响 JSON/CSV 导入导出与单条删除。
- 【版本号与 i18n】主文件 v1.27.0 共 14 处字面量更新为 v1.28.0（另含 1 处本轮新增 CSS 分区注释，共 15 处；残留 v1.27.0=0，v1.23.0 仅 1 处历史 CSS 注释）；zh/en 对称新增 11 个键（550→561），静态门禁 zh=en=561、463 处引用零缺失。
- 【验证】静态检查 PASS：14 个内联脚本块 `node --check` 全过、真实标签零外部 http(s) 引用、143 个符号齐全、i18n 561=561/引用零缺失；v1.28 专项 E2E 36/36（V 版本离线 3、C 字数预警 6、B 详情下载 3、A 滚动焦点 3、D 动效降级 4、E 历史筛选搜索 11、Y 双语 3 等）；全量回归 smoke `SMOKE_TEST_PASSED`、v1.16-edge 4/4、v1.16 34/34、v1.19 38/38、v1.20 41/41、v1.24 32/32、v1.25 31/31（合计 180 项断言 + 冒烟）。首轮 E2E 暴露 C 函数误嵌 `bindEvents()` 作用域导致初始化 ReferenceError（阶段 4 上移至 IIFE 外层修复），并修正版本号补丁仅替换首处的事务脚本缺陷（静态检查拦截后全局补换）；另修正 E2E 自身 localStorage 时序与 C 初始计数断言，产品代码修复均留痕，未伪造通过。
- 【范围控制】本轮发散 12 个候选并按统一权重评分，入选总分最高的 C/B/A/D/E 五项（A/D 强相关合并为同一主题但逐项交付）；G/H/F/K/I/N/J 经评分落选或顺延，未为凑数塞入低价值功能；未改 AES-256/权限位/随机 owner 底层，未登录 NAS、未执行 Git push、生产发布、删除用户数据、支付或对外发送。
- 【触发与归档】第二周期第 7 次定时触发（cycle-local=7，全局 trigger_number=14），2026-12-12，第二周期收官；版本目录 `upgrade-versions/versions/v1.28.0/`，版本 README `readme-（v1.28.0）.md`（根目录与版本目录双写），本地 F 盘备份结果见 run-log.json `local_backup`；另生成第二份《一周升级总结-第二周期.md》。

## v1.27.0 - 2026-12-11

- 【运行历史单条删除 + CSV 导出 P】历史面板每行新增「删除」按钮（事件委托，`data-id` 定位，删除前 `confirm` 二次确认，仅删本机摘要并持久化重渲染）；新增「导出历史CSV」`#exportHistoryCsvBtn`，导出带 UTF-8 BOM 的 `run-history_<时间戳>.csv`（时间/版本/触发/成功/总数/失败/跳过/取消/输出字节/耗时/ ZIP 共 11 列，`csvEscape` 转义），空历史友好提示；不影响既有 JSON 导出/导入。
- 【结果详情一键复制 Q】详情弹窗输出文件名与 SHA-256 改为「文本 + 复制按钮」结构（`#detailOutputNameText/#detailCopyNameBtn/#detailSha256/#detailCopyShaBtn`），`copyDetailField(kind)` 复用 `copyTextToClipboard`，空值提示、成功/失败状态反馈；SHA 与文件名均取自当前详情 `state.detailResult`，不读密码。
- 【配置导入预览确认闸门 N】选择配置文件后不再直接 `applyConfig`，先弹 `#configPreviewModal`：`buildConfigPreview()` 按 schema、语言、DPI、水印（`normalizeWmSettings`）、命名（`normalizeNameSettings`）、自定义预设分段渲染有效/将忽略/无效/缺失状态徽标；合法配置「确认导入」按钮可用，确认前当前设置不变（E2E 验证 DPI 200→200），确认后才应用；取消/关闭/遮罩/Esc 均不修改；非法 `app/schema` 禁用确认并提示。
- 【队列批量清理已成功源文件 X】文件工具栏新增「清理已完成」`#cleanDoneFilesBtn`，`getSucceededSourceNameSet()` 以成功结果 `sourceName` 精确匹配队列条目，`cleanSucceededQueueFiles()` 经 `confirm` 后仅移除队列条目、释放对应 blob URL、清理选中态并刷新列表/体检/命名预览/预览/步骤/运行态；**不删除磁盘源文件、不删除已生成结果**（E2E 验证队列清空而成功结果保留）；无匹配时友好提示，运行中点击直接返回。
- 【水印预览当前页导出 PNG J】预览控件新增「导出预览PNG」`#previewExportPngBtn`，`exportPreviewPng()` 取 `#previewStage canvas` 经 `toDataURL('image/png')` 下载 `watermark-preview_<时间戳>.png`；无预览画布时防御性提示（无文件时预览控件本就 `hidden`）。
- 【版本号与 i18n】主文件 v1.26.0 共 13 处更新为 v1.27.0（另含 1 处 v1.27 CSS 分区注释，共 14 处；残留 v1.26.0=0，v1.23.0 仅 1 处历史 CSS 注释）；zh/en 同步新增 33 个键（517→550），静态门禁 zh=en=550、452 处引用零缺失。
- 【验证】静态检查 PASS：14 个内联脚本块 `node --check` 全过、真实标签零外部 http(s) 引用、120 个符号齐全、i18n 550=550/引用零缺失；v1.27 专项 E2E 41/41（V 版本离线 3、P 历史删除/CSV/空态 9、Q 详情复制 5、N 配置预览闸门 11、X 队列清理/空态 6、J 预览 PNG/空态 4、Y 双语 3）；全量回归 smoke `SMOKE_TEST_PASSED`、v1.16-edge 4/4、v1.16 34/34、v1.19 38/38、v1.20 41/41、v1.24 32/32、v1.25 31/31。首轮 v1.16 两脚本因 `/tmp/pdf-encrypt-check/sample-text.pdf` 随环境重启被清空而 FileNotFoundError（环境夹具问题，非产品回归），用 reportlab 重建夹具后复跑全过，产品代码未因回归失败改动。
- 【范围控制】本轮发散 12 个候选并按统一权重评分，入选总分最高的 P/Q/N/X/J 五项；R（预览截图导出，与 J 同分但 headless 可测性弱）、M/L/A/D/T/F 等经评分落选或顺延，未为凑数塞入低价值功能；未改 AES-256/权限位/随机 owner 底层，未登录 NAS、未执行 Git push、生产发布、删除用户数据、支付或对外发送。
- 【触发与归档】第二周期第 6 次定时触发（cycle-local=6，全局 trigger_number=13），2026-12-11；版本目录 `upgrade-versions/versions/v1.27.0/`，版本 README `readme-（v1.27.0）.md`（根目录与版本目录双写），本地 F 盘备份结果见 run-log.json `local_backup`。

## v1.26.0 - 2026-12-10

- 【手动重试接入自动重试 C】`retryFailed()` 循环内手动重试由直接调用 `processFileItem` 改为复用 `processFileItemWithAutoRetry`（参数一致）；`#autoRetryFailed` 默认关闭时 `maxAttempts=1` 与原单次调用逐位等价，开启时最多 3 次、退避 600/1200ms，复用协作式取消，`autoRetries` 写入结果并在详情展示；不改变失败判定、冲突策略、ZIP 重建与历史记录。
- 【浏览器环境自检面板 E】配置行新增「环境自检」按钮与 `#envCheckModal`，`collectEnvChecks()` 只读检测安全上下文、WebCrypto、localStorage 探针（写后即删）、剪贴板、Wake Lock、Notification、pdfjsLib、OfflineDL、基础 API、运行环境、网络与隐私声明共 11 项；DOM API 渲染、状态色复用既有变量，支持关闭/遮罩/Esc 与焦点陷阱，每次打开重新检测；不读文件内容/密码、不发网络请求。
- 【运行历史 JSON 导出/导入 B】历史面板新增导出/导入按钮与隐藏 `#historyInput`；导出 `{app,kind:'run-history',schema:1,exportedAt,history}` 复用 `downloadTextFile`，仅摘要、不含密码；导入兼容数组或 `{history:[]}`，白名单规范化、按 id 合并去重（同 id 覆盖）、倒序、上限 20、持久化重渲染；损坏 JSON/空数组友好提示且不破坏当前历史。
- 【生成期屏幕常亮 S】新增 `wakeLockSentinel` 与 `acquire/release/syncScreenWakeLock`，在 `updateRunState()` 末尾统一接入，generate/retryFailed 两条路径开始获取、结束/取消/失败释放；`visibilitychange` 回前台且运行中重获；不支持环境静默降级，不持久化、不申请敏感权限。
- 【结果详情前后导航 W】详情弹窗新增 `#detailPrevBtn/#detailNavLabel/#detailNextBtn`，`getDetailNavItems()` 取有效结果序列，`updateDetailNav()` 按当前 uid 定位并更新 `i/total` 与边界禁用（不循环），`navigateDetail()` 越界直接返回；详情可见时 ArrowLeft/Right 导航，Esc 关闭沿用既有分支。
- 【版本号】主文件 v1.25.0 共 13 处更新为 v1.26.0（残留 v1.25.0=0；v1.23.0 仅 1 处 CSS 历史注释）；zh/en 同步新增 45 个键（472→517）。
- 【验证】v1.26 专项 E2E 39/39（V 版本/离线 3、C 手动重试 4、B 历史导入导出 8、S 常亮 4、E 环境自检 7、W 详情导航 7、Y 双语 4）；smoke `SMOKE_TEST_PASSED`，edge 4/4、v1.16 34/34、v1.19 38/38、v1.20 41/41、v1.24 32/32、v1.25 31/31；14 个内联脚本块 `node --check` 全过、真实标签零外部 http(s) 引用、77 符号齐全、i18n 517=517/429 引用零缺失。静态检查首跑发现一次性补丁脚本版本号替换上限缺陷（仅替换 1 处），由 fix 脚本补换剩余 10 处后 PASS；专项 E2E 首轮 30/34 的 4 个 FAIL 均为测试脚本选择器/等待/时序问题，修复后 39/39，产品代码未因 E2E 失败改动。
- 【范围控制】M 协作式取消 pending 慢夹具 E2E 继续顺延 v1.27（本轮 smoke 取消段已覆盖）；N/X/H/L/A/F/D/V 经评分落选（N 为第一替补，本轮未触发替换）；未改 AES-256/权限位/随机 owner 底层，未登录 NAS、未执行 Git push、生产发布、删除用户数据、支付或对外发送。
- 【触发与归档】第二周期第 5 次定时触发（cycle-local=5，全局 trigger_number=12），2026-12-10；版本目录 `upgrade-versions/versions/v1.26.0/`，版本 README `readme-（v1.26.0）.md`（根目录与版本目录双写），本地 F 盘备份 5/5 校验成功，结果见 run-log.json `local_backup`。

## v1.25.0 - 2026-12-09

- 【非安全上下文加密自动降级 A】新增 `isWebCryptoSecure()`/`applyInsecureContextGuard()`：`http://` 明文（如 NAS `http://192.168.1.3:8766`）等非安全上下文下禁用依赖 WebCrypto 的 open-password/permissions/random 选项、自动切“不加密”、隐藏密码字段并显示可读提示 `#insecureContextHint`；file://、localhost、https 安全上下文不干预，加密模式不持久化；`processFileItem` 加密分支增加运行时兜底 throw，失败进入既有失败分支不冒充成功。对应 NAS 问题③前端根因（非安全上下文 `crypto.subtle` 不可用导致 AES-256 生成失败）。
- 【NAS/局域网取文件引导 Z】文件区新增原生 `<details class="nas-help-details">`：说明浏览器沙箱限制，给出 SMB 映射（`\\NAS-IP\共享文件夹`，示例 `\\192.168.1.3\Public`）与 File Station 下载两种方式；纯静态、零 JS、零网络请求；本离线版不含服务端目录接口。
- 【i18n 质量门禁 Y】`static-check.py` 新增 zh/en 键集合一致性（各 472 键）与 HTML `data-i18n*`/`tr()`/`I18n.t()` 字面量引用完整性（384 引用零缺失）检查；动态拼接前缀 `preflight.` 白名单并校验 6 个字典支撑键。
- 【批次失败汇总 C】结果区新增 `#failureSummary`：批次结束按归一化错误分组（错误×N+源文件名），“复制全部失败诊断”聚合版本/时间/序号/源文件/输出名/错误并复用脱敏原则（不含密码、文件内容、Cookie/token）；运行中隐藏、成功批次自动隐藏。
- 【手机拍照/相册导入 S】新增 `#chooseCameraBtn`（桌面隐藏，`@media (max-width:820px),(pointer:coarse)` 显示）与 `#cameraInput`（`accept="image/*" capture="environment"`），change 复用既有 `addFiles`。
- 【版本号】主文件 v1.24.0 共 9 处更新为 v1.25.0（残留 v1.23.0 仅 1 处 CSS 历史注释）；zh/en 同步新增 14 个键。
- 【验证】v1.25 专项 E2E 31/31（V 版本/离线 3、A1 安全上下文不误伤 3、A2 非 loopback HTTP 自动降级并生成成功 6、Z 引导 5、C 失败汇总/复制/隐藏 5、S 移动拍照 4、Y 双语 5）；smoke `SMOKE_TEST_PASSED`，edge 4/4、v1.16 34/34、v1.19 38/38、v1.20 41/41、v1.24 专项 32/32；14 个内联脚本块 `node --check` 全过、真实标签零外部 http(s) 引用、42 符号齐全、i18n 472=472/384 引用零缺失；测试输出无密码明文。静态检查首跑发现 `preflight.` 动态前缀被误判 missing，核实为合法拼接（6 个字典键支撑）后改为白名单+支撑校验，属测试脚本修正，产品代码未改。
- 【范围控制】M 协作式取消确定性 pending 慢夹具 E2E 继续顺延 v1.26（本轮 smoke 取消段已覆盖）；L 存储探测、J 整包方案库、H 焦点环、T 密码显隐、D 纸张安全区、V 多层水印经评分落选；未改 AES-256/权限位/随机 owner 底层，未登录 NAS、未执行 Git push、生产发布、删除用户数据、支付或对外发送。
- 【触发与归档】第二周期第 4 次定时触发（cycle-local=4，全局 trigger_number=11），2026-12-09；版本目录 `upgrade-versions/versions/v1.25.0/`，版本 README `readme-（v1.25.0）.md`（根目录与版本目录双写），本地 F 盘备份状态见 run-log.json `local_backup`。

## v1.24.0 - 2026-12-08

- 【PDF 页面范围选择 P】DPI 区新增 `#pdfPageRange`（如 `1-3,5`，留空=全部页），converter 新增 `parsePageRange/pageInRange`，渲染层跳过未选中页，下游水印/合成/PNG 导出基于过滤后 canvas 天然一致；非法格式由 validate 拦截并禁用生成，越界页运行时友好失败且不冒充成功；水印预览显式传 null 不受影响；偏好持久化 `wb-image-pdf-page-range-v1`，运行中禁用。
- 【输出 PDF 元数据 M】加密区后新增可折叠「输出 PDF 元数据（可选）」：标题/作者/主题/关键词 + 默认勾选的 Producer 清理；`canvasesToPdf` 在 save 前写入，keywords 按数组传入（pdf-lib `setKeywords` 要求数组），各字段独立容错，`setProducer('')` 覆盖 pdf-lib 默认标识；偏好持久化 `wb-image-pdf-metadata-v1`。输出为全新栅格化 PDF，不继承源元数据。
- 【体检点击定位 I】重复内容提示从 `row.warning`（误带“解析失败：”前缀）拆到独立 `row.notice`；体检文件行可点击（role=button/tabindex/Enter/Space），`locateQueueFile` 滚动+高亮+聚焦，重复组新增「定位首个重复文件」按钮；只定位不删除/移动/重命名文件，目标被筛选过滤时友好提示。
- 【全局异常兜底 U】新增独立 `#globalErrorGuard` 容器，监听 `error`（过滤资源错误）与 `unhandledrejection`，同类 3s 节流，普通用户只见友好提示；`buildGlobalDiagnostic` 生成含版本/时间/UA/错误类型/message/stack 摘要的脱敏诊断（不含文件名、内容、密码/Cookie/token），可复制、可关闭；不阻断主流程。
- 【ZIP 条目排序 Z】`#zipEntrySort` 支持生成顺序（默认）/名称 A–Z/名称 Z–A，`buildZipEntries` 稳定排序且 manifest 固定末尾、manifest 记录 `zipEntrySort`；默认 order 与 v1.23 字节顺序等价；偏好持久化 `wb-image-pdf-zip-sort-v1`，change 后重建预构建 ZIP blob。
- 【版本号】主文件 v1.24.0 共 9 处（含 `#appVersion`、运行历史、collect/export fallback 与新增文案），残留 v1.23.0 仅 1 处 CSS 历史注释；zh/en 文案同步。
- 【验证】v1.24 专项 E2E 32/32（V 版本/离线、P 页范围 6、M 元数据 6、I 定位 5、U 异常 5、Z 排序 7）；smoke `SMOKE_TEST_PASSED`，edge 4/4、v1.16 34/34、v1.19 38/38、v1.20 41/41；14 个内联脚本块 `node --check` 全过、真实标签零外部 http(s) 引用、68 符号齐全；测试输出无密码明文。E2E 驱动修复产品缺陷 G05b（keywords 数组化 + 字段独立 try + Producer 清理）与两处测试脚本缺陷。
- 【范围控制】B 协作式取消确定性 pending 慢夹具 E2E 继续顺延 v1.25（本轮 smoke 取消段已通过）；W 手动密码强度、S 存储 schema 迁移、Kbd 结果键盘导航、Big 大文件预估警告经评分落选；未改加密底层，未执行 Git push、生产发布、删除用户数据、支付或对外发送。
- 第二周期第 3 次定时触发（全局 trigger_number=10，cycle-local=3）；已生成版本专属全角括号 README，完成云端归档；Windows F 盘备份结果以 run-log.json 的 local_backup 字段为准。

## v1.23.0 - 2026-12-07

- 【结果排序与筛选统计联动 A】结果工具栏新增 `#resultSort` 下拉（生成顺序/名称 A–Z/名称 Z–A/体积从大到小/耗时从多到少/失败优先），选择持久化到 localStorage（`wb-image-pdf-result-sort-v1`）；`getVisibleResults()` 在状态+搜索筛选后稳定排序（名称 `localeCompare('zh-Hans-CN',{numeric,sensitivity:'base'})`），`#resultStats` 总输出字节改为基于当前可见结果归约，筛选/排序后统计与可见列表一致；批次成功/失败/跳过总览仍由 `#resultSummary` 保留；运行中禁用排序下拉。
- 【占位符点击插入 E】水印文字框新增 `{date}/{time}/{index}/{original}/{name}` 快捷 chips，PDF 命名模板新增 `{original}/{name}/{ext}/{date}/{time}/{index}/{wm}` chips；点击在光标处 `setRangeText` 插入并派发 input，复用既有校验、持久化与预览刷新，不绕过校验。
- 【结果区无障碍 C】结果行勾选框 `aria-label` 改为含输出文件名的 `result.selectAria`；`#resultList` 加 `role="list"`、`.result-row` 加 `role="listitem"`；`#resultSummary` 的 `aria-live="polite"` 经核查 v1.22 已具备，未重复改动。
- 【水印角度快捷预设 G】水印角度字段新增 0°/45°/-45°/90° 快捷按钮，点击写入角度并触发既有参数变更与预览刷新；当前角度按钮高亮（`is-active`/`aria-pressed`），手动输入匹配角度同步高亮，运行中禁用。
- 【体检重复内容一键去重勾选 F】复用队列体检 SHA-256 内容指纹，在重复组汇总项新增“仅保留首个参与生成（取消其余重复勾选）”按钮；仅调整勾选状态（全未选默认态建立显式选择，已有勾选态仅处理重复组），**绝不删除/移动/重命名任何文件**，操作后刷新文件列表、全选态、命名预览与体检列表并提示取消数量，可随时手动重新勾选，完全可逆；修复按钮漏设 `id='queueDedupeBtn'` 的产品缺陷。
- 【版本号】4 处运行值更新为 v1.23.0（`#appVersion`、运行历史、collectConfig、exportConfig fallback），另含 CSS 注释 1 处版本标记共 5 处；zh/en 文案同步新增。
- 【验证】v1.23 专项 E2E 23/23（G 角度预设、E 占位符插入、C 无障碍语义、A 排序/筛选统计/持久化、F 体检去重勾选不删文件、零外链无 pageerror）；smoke `SMOKE_TEST_PASSED`，edge 4/4、v1.16 主回归 34/34、v1.19 38/38、v1.20 41/41；14 个内联脚本块 `node --check` 全过、真实标签零外部 http(s) 引用；测试输出无密码明文。
- 【范围控制】B 协作式取消确定性 pending 慢夹具 E2E 继续顺延 v1.24（本轮 smoke 取消段已稳定通过）；K 水印字符计数、I 体检定位、M 历史摘要复制、D 配置原子导入、Q ZIP 排序、N 移动触控增强经评分落选；未改加密底层，未执行 Git push、生产发布、删除用户数据、支付或对外发送。
- 第二周期第 2 次定时触发（全局 trigger_number=9，cycle-local=2）；已生成版本专属全角括号 README，完成云端归档与 Windows F 盘备份（HTML/README 哈希与云端一致，结果以 run-log.json 的 local_backup 为准）。

## v1.22.0 - 2026-12-06

- 【水印布局 G】水印参数新增「布局」下拉：平铺（默认，兼容旧版）/ 居中单条；`normalize/collect/apply/readOpts` 全链路贯通 `layout`，引擎 `Watermark.apply` 新增 center 分支（页面中心单条、按页宽 72% 自适应字号、复用角度/颜色/透明度），默认 tile 单行路径与 v1.21 等价；选择持久化到 localStorage。
- 【水印占位符与多行 K】水印文字由单行输入改为多行文本框（maxlength 120），支持 `{date}/{time}/{index}/{original}/{name}` 白名单占位符（`{index:03d}` 宽度补零），生成/重试按每个文件上下文渲染，未知占位符原样保留；引擎支持 `\n` 多行绘制（平铺/居中均支持）。
- 【离开保护 O】生成进行中（`state.running`）挂载 `beforeunload` 离开确认，生成结束/失败/重置后自动卸载，不阻断正常文件下载。
- 【无障碍 R】表单校验错误联动 `aria-invalid` / `aria-describedby`，覆盖水印 6 项、命名 2 项、加密 4 项；命名模板独立校验路径（`validateNameTemplates`）同步补齐 ARIA。
- 【队列键盘 S】文件列表聚焦时按 `Delete` 移除聚焦文件（清理选中态与 blob URL、焦点移到相邻行、运行中保护）；聚焦文件列表时 `Ctrl/⌘+A` 全选可见文件（仅在文件列表内拦截，不影响输入框原生全选）；快捷键帮助弹窗同步新增两条说明（zh/en）。
- 【版本号】4 处运行值更新为 v1.22.0（`#appVersion`、运行历史、collectConfig、exportConfig fallback），历史注释中的旧版本号保留；zh/en 文案同步新增。
- 【验证】v1.22 专项 E2E 23/23（G 布局切换/生成/刷新持久化、K 占位符替换与多行/未知保留、O 离开保护挂载与卸载、R 水印与命名 ARIA 联动、S Delete 移除与 Ctrl+A 全选、零外链无 pageerror）；smoke `SMOKE_TEST_PASSED`，edge 4/4、v1.16 主回归 34/34、v1.19 38/38、v1.20 41/41；14 个内联脚本块 `node --check` 全过、真实标签零外部 http(s) 引用；测试输出无密码明文。
- 【范围控制】B 协作式取消确定性慢夹具 E2E 顺延 v1.23（现有 smoke 取消段已通过）；每文件独立水印（M）、统一纸张 A4/Letter（H）、复制结果摘要（P）、队列体检增量（E，现有页数/体积/重复指纹已覆盖）顺延；未改加密底层，未执行 Git push、生产发布、删除用户数据、支付或对外发送。
- 第二周期第 1 次定时触发（全局 trigger_number=8，cycle-local=1）；已生成版本专属全角括号 README，完成云端归档与 Windows F 盘备份（结果以 run-log.json 的 local_backup 为准）。

## v1.21.0 - 2026-12-06

- 【默认行为·加密方式】加密方式下拉默认选中项由第 1 项「不加密」改为第 4 项「每文件随机权限密码（random）」：直接生成默认产出加密 PDF（打开/打印免密，编辑等受限操作需随机所有者密码）；需要不加密时手动切回第 1 项。加密模式无 localStorage 持久化，改 HTML 默认值即对所有新打开生效。
- 【文案同步】zh/en `security.modeNone` 去掉「默认/default」标记、`security.modeRandom` 增加「默认/default」标记，HTML option fallback 同步；新增 zh/en `security.randomExportHint`（带 `{n}` 数量占位）。
- 【生成后强提示·不自动下载】random 批次完成后结果区显示醒目警示条 `#randomExportHint`（复用 `.random-pw-warn` 样式），按 `n>0 && !state.running` 驱动，引导立即点「导出随机权限密码清单」或在结果详情复制；导出复用现有 `#exportRandomPwBtn`/`buildRandomPasswordCsv()` 管线，不自动下载 CSV，避免明文密码文件意外落盘。
- 【版本号】4 处运行值更新为 v1.21.0（`#appVersion`、运行历史、ZIP manifest、错误诊断 fallback），历史注释中的 v1.20.0 保留。
- 【验证】v1.21 专项 E2E 17/17（首次加载默认 random、random 字段可见、none 未选中、默认生成加密且空密码 `decrypt('')=1`、生成期不自动下载、完成提示含数量与导出引导、导出按钮 blob 启用、CSV 表头/行数、切 none 隐藏字段、零外链无 pageerror）；v1.20 专项 41/41、v1.19 专项 38/38、v1.16 主回归 34/34、边界负向 4/4、冒烟 SMOKE_TEST_PASSED；14 个内联脚本块 `node --check` 全过、零外部请求；测试输出无密码明文。
- 【测试适配】v1.16 回归副本夹具显式选 none（原“默认不加密”用例）；smoke 副本版本断言更新为 v1.21.0、run 前显式选 none，并将协作式取消注入延迟 300ms→1200ms 以消除当前环境时序竞态（经 v1.20 基线对照复现，确认非本版本回归）；`upgrade-versions/` 历史归档脚本未改。
- 【范围控制】仅做默认值最小移动 + 完成态导出强提示，未做 `bindEvents`/`onParamChange` 拆分等顺延重构；不自动下载密码 CSV（用户明确选择“强提示”而非自动导出）。手动升级，未创建定时任务，`completed_triggers` 保持 7、`runs` 不追加；已生成版本专属全角括号 README，完成云端归档与 Windows F 盘备份（结果以 run-log.json 为准）。

## v1.20.0 - 2026-12-06

- 【重构·加密选项收敛】抽取 `buildEncryptionOptions(security)` 统一 open-password / random / permissions 三分支的 algorithm、8 个权限字段与 owner 注入，新增 `SECURITY_ALGORITHM`/`READ_ONLY_PERMISSIONS` 常量；`applyPdfEncryption` 仅负责库检查、选项构建与调用。重构为行为等价：专项 `/P` 矩阵实测仅打印 `0xfffff8c4`、全选 `0xfffffffc`、全不勾 `0xfffff0c0`，与 v1.19 产物逐位一致。
- 【文案修正·permissions 详情】新增 `encryptionStatusKey(item)` 统一未加密/random/permissions/open 四态；新增中英文 `detail.encryptedPermissions`（“已加密（AES-256 权限声明，打开免密；编辑等操作需所有者密码）”），修正 permissions 模式（空 user、无打开密码）此前误显“已加密（AES-256 打开密码）”的误导；random/open/none 文案不变。
- 【权限位评估·不改库】复核内联加密库 `buildPermissions`/`computePerms` 与产品 `collectSecuritySettings`：bit3/4/5/6/9/10/11/12 映射正确；`0x40/0x80` 为 PDF 保留位（bit7/8，规范要求置 1）而非表单/辅助位（表单为 bit9=`0x100`）；`allowExtraction` 跟随复制、`allowHighQualityPrint` 跟随打印为界面简化绑定，非漏配；第三方库源码未改。
- 【验证】v1.20 专项 E2E 41/41（permissions 三组 `/P` 位矩阵、空 user/owner/错误密码解密级别、AES-256 V5/R6、详情三态、localStorage 无密码、零外链、无 pageerror），v1.19 专项回归 38/38、v1.16 主回归 34/34、边界负向 4/4、冒烟通过（版本断言更新为 v1.20.0）；14 个内联脚本块 `node --check` 全过、零外部请求；测试输出无密码明文。
- 【范围控制】`bindEvents`/`onParamChange` 超大函数拆分、`el/state` 模块化、`pwa/` 源拆分与构建链顺延 v1.21（建议先建 Git 与单元测试）；permissions 详情权限明细弹窗、提取/高清打印与复制/打印的 UI 解耦因改变交互契约列为非目标，需用户确认。
- 手动升级，未创建定时任务，`completed_triggers` 保持 7、`runs` 不追加；已生成版本专属全角括号 README，完成云端归档与 Windows F 盘备份（结果以 run-log.json 为准）。

## v1.19.0 - 2026-12-06

- 【语义修正·random 随机密码】修复 v1.17/v1.18 把“每文件随机密码”当作打开密码、导致“一打开就要求输入密码”的问题：random 模式改为 PDF 标准“空打开密码（user 为空）+ 非空所有者密码（owner）+ `/P` 仅打印”，**打开与打印免密**，修改/复制/批注/提取/组装等操作在标准阅读器中需输入 16–18 位随机所有者密码；与 v1.16 权限声明模式同源，内联加密库已验证支持空 user 派生。
- 【文案与清单】随机密码清单 CSV 表头由“打开密码”改为“所有者权限密码（打开/打印免密，编辑需密码）”；模式选项、标签、提示、说明、导出按钮、详情标签与中英文案同步为所有者权限语义；详情加密状态新增 random 专用文案“已加密（AES-256 随机权限密码，打开/打印免密）”。
- 【不变项】open-password 模式保持 v1.18 行为（用户打开密码 + 独立随机 owner + 只读/打印）；permissions 模式不变；水印、命名、队列、ZIP、主题等无关模块未改动。
- 【验证】v1.19 专项 E2E 38/38（空密码 `decrypt('')=1`、owner 密码 `=2`、错误密码 `=0`、空 user 身份仅打印且拒绝修改/提取/批注/组装/表单、AES-256/V5/R6、CSV 表头与数据一致、localStorage 无密码、零外部请求、无 pageerror），v1.16 回归 34/34、边界负向 4/4、冒烟通过；14 个内联脚本块 `node --check` 全过、零外部请求；4 份测试输出均不含真实随机密码。
- 【诚实告知】`/P` 为建议性、可被忽略权限的编辑器或部分手机 App 绕过，离线工具无 DRM；打开免密意味着持文件者可查看/打印，owner 仅用于合规阅读器解除编辑限制；owner 不主动导出则无法在阅读器解除限制（但不影响打开与打印）；导出的 CSV 为明文敏感文件。
- 【范围控制】v1.18 第 4 项源代码深度重构顺延 v1.20.0；permissions 模式详情文案统一、加密库权限位映射评估一并列入 v1.20。
- 手动升级，未创建定时任务，`completed_triggers` 保持 7、`runs` 不追加；已生成版本专属全角括号 README，完成云端归档与 Windows F 盘备份（结果以 run-log.json 为准）。

## v1.18.0 - 2026-12-06

- 【安全加固·手机端加密 bug1】打开密码/随机密码模式统一为 AES-256（V5/R6/256）+ 默认“只读+打印”权限位（修改/复制/批注/提取/组装关闭），并为每个 PDF 随机生成独立所有者密码（16–18 位四类字符，仅作本次加密局部变量，不写入内存 Map、CSV、localStorage、日志或报告）；用打开密码查看时标准阅读器按 `/P` 限制操作，owner 无人知晓故无法在阅读器解除。
- 【诚实告知边界】`/P` 为建议性、可被忽略，离线工具无法阻止持正确密码者截图、打印为 PDF、提取页面图像或用忽略权限的编辑器另存副本；水印已烧录页面像素。新增手机兼容提示：AES-256 需较新阅读器（推荐 Adobe Acrobat、新版 WPS、Chrome/Edge），微信/QQ 内置预览或老旧阅读器可能不支持或忽略权限；手机“完全免密打开”最可能是内置预览兼容不佳或测试的是 v1.15 及以前产物（加密自 v1.16 才引入，非 v1.15 回归）。
- 【bug2 移动浅色】无手动选择时首屏固定浅色（不再跟随手机系统深色），声明 `color-scheme: light/dark` 缓解浏览器强制反色，窄屏主题按钮 `flex:1 1 auto;min-width:120px` 且触控高度 ≥40px；手动切换仍持久化。
- 【bug3 占位符】`{original}` 改为不含扩展名主名、`{ext}` 改为含点小写扩展名；支持 `{index:03d}` 等宽度补零（修复 `03d` 含字母导致占位符残留）；输出末尾智能去重并统一 `.pdf/.zip`（`sample-a.pdf.pdf` → `sample-a.pdf`，`photo.jpg` → `photo.pdf`，`UPPER.PDF` → `UPPER.pdf`）。
- 【验证】v1.18 专项 E2E 75/75（加密 37、移动浅色 17、命名 21），v1.17 回归 36/36、v1.16 回归 34/34、边界负向 4/4、冒烟通过；14 个内联脚本块 `node --check` 全过、零外部请求；密码零持久化核查通过。
- 【范围控制】用户第 4 项“按通用规范重构源代码”经评估拆至 v1.19.0 独立版本（业务分区/模块地图/JSDoc/统一命名），本版不做大规模重命名以降低与安全修复耦合的回归风险。
- 手动升级，未创建定时任务，`completed_triggers` 保持 7、`runs` 不追加；已生成版本专属全角括号 README，完成云端归档与 Windows F 盘备份（结果以 run-log.json 为准）。

## v1.17.0 - 2026-12-06

- 新增“每文件随机密码”加密模式：每个 PDF 自动生成 16–18 位、含大小写字母/数字/英文符号的独立随机密码，AES-256（V5/R6/256）加密，无需手填即可批量生成。
- 密码零持久化：仅存于当次页面内存，不写入 localStorage、结果 CSV、ZIP manifest、运行日志或版本报告；结果详情默认掩码显示、可一键复制，用户可主动导出 UTF-8 BOM 密码清单 CSV（序号/原始文件名/输出文件名/打开密码/SHA-256 指纹/生成时间）。
- 明确边界：未导出清单或未复制即关闭/刷新页面，密码不可找回、对应 PDF 无法打开，界面已强警示；字面“严格销毁式、不显示不导出”模式本次未实现（会导致成品永久无法打开），留待用户明确要求后另起补丁版本。
- 随机模式复用 v1.16 安全能力：最终密文 SHA-256 写入详情/结果 CSV/ZIP manifest（`encryptionMode=random`），加密项拦截应用内预览，加密失败不回退明文；ZIP 容器本身不加密。
- 36 项专项 Playwright E2E、34 项 v1.16 回归、4 项边界负向与 v1.15 冒烟全部通过；手动升级，未创建定时任务，`completed_triggers` 保持 7。
- 已生成版本专属全角括号 README，完成云端归档与 Windows F 盘备份（结果以 run-log.json 为准）。

## v1.16.0 - 2026-12-06

- 安全诊断：核查 v1.5.0–v1.15.0 共 11 个版本，确认“PDF 未加密”自 v1.5 起从未实现写入加密（非 v1.15 回归）；v1.15 产物为图片型 PDF、无可直接编辑文本层。
- 新增可选 AES-256 打开密码（V5/R6/Length256）与所有者密码、细粒度权限声明（打印默认允许，复制/修改/批注/表单/组装默认关闭）；默认“不加密”保持 v1.15 行为。
- 新增最终 PDF 的 SHA-256 完整性指纹，写入结果详情、结果 CSV（加密状态/算法/指纹三列）与 ZIP manifest（逐条目加密元数据与指纹，顶层 `zipEncryption=false`）。
- 加密 PDF 拦截应用内预览并提示下载后用支持 AES-256 的阅读器打开；加密失败不回退明文；密码仅存于当次内存，不写入 localStorage/CSV/manifest/日志。
- 修正安全说明：权限位为 advisory、图片化水印不能防 OCR/截图/替换页面、SHA-256 仅检测篡改；ZIP 容器本身不加密。
- 34 项专项 Playwright E2E、4 项边界/负向测试与 v1.15.0 回归冒烟全部通过；手动升级，未创建定时任务，`completed_triggers` 保持 7。
- 已生成版本专属全角括号 README，完成云端归档与 Windows F 盘备份（结果以 run-log.json 为准）。

## v1.15.0 - 2026-12-05

- 新增 ZIP 输出清单 `manifest.json`：全部 ZIP 与选中 ZIP 均记录源文件、输出名、字节数、状态、耗时和生成时间，冲突时自动使用 `manifest-2.json`。
- 新增文件队列键盘排序：聚焦文件行后可用 `Alt+↑/↓` 调整顺序，排序后恢复焦点，并补充快捷键帮助。
- 新增失败自动重试：默认关闭，开启后最多初始尝试加 2 次重试，退避 600ms/1200ms，等待期间响应暂停和停止。
- 新增批次完成本地通知：可选开启浏览器 Notification，不支持或拒绝授权时降级为页面状态，不发起网络请求。
- 新增重复文件内容指纹检测：使用本地 SHA-256 识别同内容文件，仅在队列体检和文件行提示，不自动删除、跳过或移动。
- 候选发散 11 个，按统一评分表选出最优 5 个在同一版本组合实施；静态检查、专项 Playwright 冒烟和 v1.14.0 回归冒烟均通过。
- 已生成版本专属全角括号 README，完成本地 Windows `F:\我的小程序\pdf-watermark-tool` 备份与 SHA-256 校验；验证报告因备份后补充章节产生哈希冲突，最终报告按规则另存为 `_retry` 文件。
- 第 7 次定时触发完成后生成《一周升级总结.md》。

## v1.14.0 - 2026-12-04

- 新增本地运行历史统计仪表盘：汇总运行次数、文件数、成功/失败/跳过、成功率、输出体积、总耗时、平均耗时和最近运行时间。
- 新增批量进度 ETA 与处理速率：运行中估算剩余时间和每分钟处理数，完成、取消、清空或重试时正确重置。
- 新增 ZIP 扁平化目录选项：默认保留子目录，开启后仅保留文件名并自动处理重名条目，全部 ZIP 与选中 ZIP 统一生效。
- 新增文件队列拖拽排序：桌面端可拖拽调整顺序，保留上移/下移按钮，并在非运行、默认排序和无搜索状态下启用。
- 新增输入队列勾选与仅处理选中文件：支持单行勾选、全选/半选和当前可见文件选择；无勾选时保持处理全部文件。
- 候选发散 11 个，按统一评分表选出最优 5 个在同一版本组合实施；专项 Playwright 冒烟、v1.13.0 回归冒烟和静态检查均通过。
- 已生成版本专属全角括号 README，并完成本地 Windows `F:\我的小程序\pdf-watermark-tool` 备份与 SHA-256 校验。

## v1.13.0 - 2026-12-03

- 新增逐文件命名预览与冲突预检：展开后可按当前模板和 `rename/skip/overwrite` 策略查看每个源文件的预计输出路径、自动编号、跳过或覆盖状态。
- 新增多页水印预览控制：支持页码选择、上一页/下一页、50%–300% 缩放和复位，切换页面时本地重新应用当前水印参数。
- 增强结果 CSV：在保留原 7 列的基础上追加源文件大小字节、输出页数或图片数、生成时间。
- 完善 Blob URL 生命周期：新一轮生成、清空、重建 ZIP 或选中 ZIP 时释放旧 URL，避免多轮批量处理后的内存占用累积。
- 增强弹窗可达性：结果详情、应用内 PDF 查看器和图片查看器统一焦点圈定、关闭后焦点归还，并补充 `role="dialog"`、`aria-modal`、`aria-live` 和 `role="alert"` 语义。
- 候选发散 11 个，按统一评分表选出最优 5 个在同一版本组合实施；专项 Playwright 冒烟与 v1.12.0 回归冒烟均通过。
- 已生成版本专属全角括号 README，并完成本地 Windows `F:\我的小程序\pdf-watermark-tool` 备份与 SHA-256 校验。

## v1.12.0 - 2026-12-02

- 新增文件队列手动上移/下移排序，手动调整后自动切回默认排序并同步命名预览。
- 新增批量暂停/继续：在文件边界安全等待，不中断当前 PDF 转换和水印烧录。
- 新增处理前队列体检：本地统计文件数、总大小、PDF 页数、图片尺寸和办公文档数量。
- 新增结果详情弹窗：集中查看输出名、源文件、状态、耗时、输出大小、页数和错误说明。
- 新增应用内输出 PDF 预览器：支持翻页、缩放、复位、方向键和 Esc 关闭，不发起网络请求。
- 候选发散 11 个，按统一评分表选出最优 5 个在同一版本组合实施；专项 Playwright 冒烟与 v1.11.0 回归冒烟均通过。
- 已生成版本专属全角括号 README，并完成本地 Windows `F:\我的小程序\pdf-watermark-tool` 备份与 SHA-256 校验。

## v1.11.0 - 2026-12-01

- 新增批内输出冲突策略：`rename` 自动编号、`skip` 跳过重复输出、`overwrite` 允许批内同名并在 ZIP 中去重；策略持久化并纳入配置导入导出。
- 新增结果勾选与选中项 ZIP：成功结果可勾选、全选，选中状态在筛选和重渲染后保留，选中 ZIP 由本地 MiniZip 生成。
- 新增一键恢复全部本地设置：确认后清理本工具已知 localStorage 键并刷新，不删除用户文件。
- 新增本地运行历史：最多保存 20 条批次摘要，仅记录统计信息，不保存文件内容或 blob URL。
- 增强图片查看器：支持上一页/下一页、页码、50%–300% 缩放、复位、方向键翻页和 Esc 关闭。
- 候选发散 10 个，按统一评分表选出最优 5 个在同一版本组合实施；专项 Playwright 冒烟与 v1.10.0 回归冒烟均通过。
- 已生成版本专属全角括号 README，并完成本地 Windows `F:\我的小程序\pdf-watermark-tool` 备份与 SHA-256 校验。

## 2026-12-01 - v1.10.0 同版本代码精简

- 移除未被业务调用的内联 JSZip 库，批量 ZIP 继续使用自研 MiniZip。
- 移除两个已被命名模板逻辑取代的死函数，并清理中英文词典中被覆盖的重复 i18n 键。
- 文件由 3,846,857 bytes 降至 3,204,271 bytes，减少 16.70%；版本号保持 v1.10.0。
- 保留 PDF、图片、文件夹、ZIP、CSV、配置、水印预设、筛选搜索、快捷键、移动端、批量取消和预检等全部既有功能。
- 已通过 HTML 解析、13 个内联脚本 `node --check`、Playwright 冒烟和离线/ZIP/水印定向检查。

## 2026-12-01 - HTML 文件名英文规范化

- AI 生成的工作主文件更名为 `pdf-watermark-tool.html`。
- v1.6.0–v1.10.0 版本化 HTML 分别更名为 `pdf-watermark-tool_v<version>.html`，文件内容与 SHA-256 不变。
- v1.5 用户提供的不可变原始基线保留 `图片型PDF水印工具_离线版_v1.5.html` 原名。
- 历史版本目录中的方案、验证报告、manifest 和源码快照保留当时路径，作为审计记录。

## v1.10.0 - 2026-11-30

- 新增结果列表筛选与关键词搜索，支持全部/仅成功/仅失败和输出名、源文件名匹配；筛选只影响展示，不影响 ZIP、CSV、重试和下载。
- 新增键盘快捷键帮助弹窗，支持 `?` 打开帮助、`/` 聚焦文件搜索、Esc 关闭弹窗，并补充可见焦点样式和 ARIA 语义。
- 增强移动端触控与响应式布局，优化 390px 视口下帮助弹窗、结果筛选栏、运行条和结果操作按钮。
- 新增协作式批量停止，生成或重试可在文件边界停止，保留已完成结果并继续下载、打包和导出 CSV。
- 新增导入预检明细，逐项提示不支持格式、系统/隐藏文件、空文件和重复文件。
- 已通过静态检查、业务 JS 语法检查和 Chromium Playwright 冒烟测试，覆盖五项新能力、批量生成、失败负向用例、取消、移动端视口和 pageerror 检查。

## v1.9.0 - 2026-11-29

- 新增失败项一键重试：保留成功结果，仅重跑失败文件，并重建 ZIP、CSV 和结果统计。
- 新增批量进度明细，显示当前序号、总数和文件名，完成后显示总进度。
- 新增文件列表搜索与名称/大小排序；搜索排序仅影响展示，不改变原始处理队列。
- 新增失败错误诊断复制，包含版本、源文件、输出文件、时间和错误信息。
- 新增深色模式，支持手动切换、系统偏好初始化和本地记忆。
- 已通过静态检查与 Chromium Playwright 冒烟测试，覆盖五项新能力、损坏文件失败、失败重试恢复、剪贴板诊断、主题持久化和 pageerror 检查。

## v1.8.0 - 2026-11-29

- 新增配置 JSON 导入/导出，可备份和恢复语言、DPI、水印参数、命名模板与自定义水印模板。
- 新增结果 CSV 清单，包含原始路径、输出路径、状态、输出字节数、耗时和错误信息；CSV 使用 UTF-8 BOM。
- 新增结果统计，汇总总输出体积与总耗时。
- 新增自定义水印模板保存、刷新恢复、下拉选择和删除，模板独立存储在本机 localStorage。
- 新增 `Ctrl/⌘ + Enter` 快捷生成，以及 `Esc` 关闭图片查看器。
- 新增粘贴导入文件，支持直接粘贴截图或文件进入既有文件队列。
- 已通过 Chromium Playwright 冒烟测试，覆盖五项新能力、PNG 生成、CSV 下载、中英文界面和 pageerror 检查。

## v1.7.0 - 2026-11-29

- 新增 PDF 输出文件名模板，支持 `{original}`、`{name}`、`{ext}`、`{date}`、`{time}`、`{index}`、`{wm}` 占位符。
- 新增 5 个命名快捷模板：原文件名追加、原名-水印、日期归档、序号前缀、水印文字后缀。
- 新增 ZIP 文件名模板，支持日期和时间占位符。
- 命名设置通过 localStorage 持久化，刷新后恢复；手动修改后自动切换为“自定义”。
- 新增命名示例、非法字符/空模板校验、生成期间锁定命名输入，并保留文件夹子目录结构与同名去重。
- 已通过 Chromium Playwright 冒烟测试，覆盖模板切换、刷新记忆、重置、非法输入、PNG 生成和下载文件名断言。

## v1.6.0 - 2026-11-29

- 新增水印模板：内部使用、机密文件、草稿样张、归档封存。
- 新增水印参数本地记忆，刷新或重开页面后恢复上次设置；手动修改后自动切换为“自定义”。
- 新增“恢复默认”按钮，一键回到 v1.5 默认内部使用参数。
- 页面增加 v1.6.0 版本标识，补充中英文文案和 README 版本记录。
- 已通过 Chromium Playwright 冒烟测试，覆盖模板切换、参数记忆、重置、语言切换和 PNG 生成 PDF 主流程。

## v1.5.0 - 2026-11-29

- 归档用户提供的 `图片型PDF水印工具_离线版_v1.5.html` 作为 7 天自主迭代基线。
- 工作主文件保存为 `图片型PDF水印工具_离线版.html`，原始版本文件保留为 `图片型PDF水印工具_离线版_v1.5.html`。
- 基线 SHA-256：`ebe8e6d694f72265bed7e7abccc38e7dfaabf452d00b771d447455e4a35d4bae`。
- 初始化 `upgrade-versions/` 版本仓库，后续每日升级均在此保存方案、实施记录、验证报告、清单和快照。
