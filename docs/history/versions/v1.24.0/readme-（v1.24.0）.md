# readme-（v1.24.0）

- **版本号**：v1.24.0（MINOR，向后兼容功能组合包）
- **触发日期**：2026-12-08（Asia/Shanghai）23:00 窗口启动（实际执行跨至 2026-12-09 凌晨完成归档）。
- **触发次数**：第二个 7 天周期第 3 次定时触发（cycle-local=3，全局 trigger_number=10）；**定时任务自动执行，非手动试运行**。
- **版本主题**：PDF 页面范围与输出元数据、体检可定位与全局异常兜底、ZIP 条目排序增强包（组合实施评分最优 5 个方案 M/P/I/U/Z）。
- **基线**：v1.23.0（SHA-256 `fbf2128731fe988536ebf20d0a91c80f8ebe94c7f10ee27e728fd1effa86d245`，3,428,838 字节）。
- **最终 HTML**：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- **版本化副本**：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool_v1.24.0.html`
- **版本目录**：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.24.0/`
- **SHA-256（最终 HTML）**：`47b79fb944efe554c92e3fa2f0dc4184aac79049f3b1fe4e701e3259e745f15a`（3,452,077 字节）

---

## 一、候选创意发散与评分（共 10 个候选）

评分权重：用户价值 25、可行性 20、低回归风险 15、低维护成本 10、可测试性 10、安全合规 10、易回滚 5、工作量收益 5（风险/成本/难度类按越低越好计分）。

| 候选 | 类型 | 总分 | 结论 |
|---|---|---|---|
| M 输出 PDF 元数据自定义 + Producer 清理 | 安全/实用 | **89** | 入选 |
| P PDF 页面范围选择（指定页/区间） | 实用功能 | **89** | 入选 |
| I 体检文案修正 + 点击定位队列行 | 体验/健壮 | **88** | 入选 |
| U 全局未捕获异常兜底 + 脱敏诊断 | 健壮性 | **84** | 入选 |
| Z ZIP 条目名称排序选项 | 实用效率 | **80** | 入选 |
| W 手动密码强度实时指示 | 安全体验 | 79 | 落选：触碰加密表单 UI（v1.20 41 项回归），默认 random 模式下手动密码低频，回归成本高 |
| S localStorage schema 版本迁移与损坏自愈 | 健壮/可维护 | 78 | 落选：读码确认 WM/NAME/HISTORY/自定义预设加载均已有 try/catch 回退、布尔键不 parse，分散容错已覆盖；统一迁移增量低、启动路径回归面大 |
| Kbd 结果列表键盘导航（方向键/Enter） | 无障碍/体验 | 77 | 落选：v1.23 刚完成结果区 ARIA/list 语义，键盘 roving 导航小众、增量中，顺延 |
| Big 超大文件/页数处理前预估警告 | 健壮性 | 75 | 落选：需 pdfjs 预解析页数，与体检 `pdfPages` 能力重叠，工作量收益偏低 |
| B 协作式取消确定性 pending E2E（测试债） | 可测试性 | 74 | 落选功能名额；smoke 取消段已覆盖，独立夹具稳定性风险，继续顺延 v1.25 评估 |

> 剔除（不列为候选，避免凑数）：水印透明度/角度/布局/预设（v1.6/v1.22/v1.23 已具备）、配置导入预检、失败诊断复制、完成通知、暂停/ETA/重试/指纹/扁平化/勾选 ZIP/快捷键/拖拽上传、CSV BOM、存储写入容错、系统主题跟随、ZIP 中文编码。

**入选理由**：M/P/Z 覆盖实用与安全合规（元数据隐私、页范围效率、ZIP 组织），I/U 覆盖体验与健壮兜底（体检可操作、异常可诊断）；全部为纯前端、单文件离线、可 file:// E2E 验证、不触碰加密底层。P 与 M 同属「PDF 输出选项」子主题，I 与 U 同属「健壮性与可诊断」子主题，Z 属「批量输出组织」，整体构成连贯的「输出可控 + 队列可操作 + 异常可诊断」增强包。

## 二、关键功能与改动

1. **M 输出 PDF 元数据自定义 + Producer 清理**：加密区后新增可折叠 `<details class="metadata-details">`，含标题 `#metaTitle`、作者 `#metaAuthor`、主题 `#metaSubject`、关键词 `#metaKeywords`（maxlength=120）与默认勾选的 `#metaClearProducer`；`Converter.canvasesToPdf(canvases,onProgress,metadata)` 在 `doc.save()` 前写入。pdf-lib 的 `setKeywords` 要求数组（内部 `join(" ")`），故关键词按 `[,，;；\s]+` 拆分（每项 trim、截断 60 字符、最多 20 项）后传入；title/author/subject/keywords 各字段独立 try/catch，`setProducer('')` 独立 try 覆盖 pdf-lib 新建文档默认的 Producer 标识。偏好持久化到 `wb-image-pdf-metadata-v1`（JSON、try/catch、截断、非法回退默认），启动回填，zh/en 同步。输出为全新栅格化 PDF，不继承源 PDF 元数据。
2. **P PDF 页面范围选择**：DPI 区新增 `#pdfPageRange`（placeholder「全部页；可填 1-3,5」）+ `#err-pdfPageRange`；converter 新增 `parsePageRange(range,total)`/`pageInRange(i,parsed)`，支持空/`all`=全部、`1-3,5,7-9` 逗号/空格分隔、区间合法性校验，越界（start>total）在处理时抛友好中文错误且不冒充成功；`pdfToCanvases` 循环跳过未选中页，`fileToCanvases` 透传（仅 pdf 分支）。`readOpts`/`processFileItem` 全链路透传，水印预览 `updateSample` 显式传 `null` 不受影响；`validate()` 格式校验接入 `ERR_FIELD_MAP`，偏好 `wb-image-pdf-page-range-v1`，运行中禁用；非 PDF 忽略该设置。
3. **I 体检文案修正 + 点击定位队列行**：`inspectQueue` 给 `row` 增加 `fileId`，重复内容提示从 `row.warning`（误带“解析失败：”前缀）拆到独立 `row.notice`；体检文件行加 `data-file-id`/`role=button`/`tabindex=0`/`aria-label` 与 `is-locatable` 样式，meta 区分 warning（套前缀）与 notice（直接显示）。新增 `locateQueueFile(fileId)`：`scrollIntoView` 居中 + `queue-locate-flash` 高亮约 1.8s + focus，目标被搜索/筛选过滤时友好提示；点击或 Enter/Space 触发（事件委托）。重复组汇总项新增 `#queueLocateDupBtn` 定位首个重复文件。**只滚动/高亮/聚焦，绝不删除、移动或重命名文件**；zh/en 同步。
4. **U 全局未捕获异常兜底 + 脱敏诊断**：新增独立容器 `#globalErrorGuard`（与 engineReady 专用 `#globalError` 互不干扰），默认 hidden，含友好提示、「复制诊断」「关闭」；`initGlobalErrorGuard()` 监听 `window error`（过滤无 message 的资源错误、不 preventDefault）与 `unhandledrejection`，同类消息 3s 节流；`buildGlobalDiagnostic(err)` 输出版本、ISO 时间、UA（截断 200 字符）、错误类型、message、stack 前 1200 字符，**不含文件名、文件内容、密码/Cookie/token**（不读取内存 randomPwStore）；复制复用 `copyTextToClipboard`，启动序列尽早初始化，不阻断主流程。
5. **Z ZIP 条目名称排序**：`#zipFlatDir` 后新增 `#zipEntrySort`（`order` 生成顺序默认 / `nameAsc` A–Z / `nameDesc` Z–A），偏好 `wb-image-pdf-zip-sort-v1`（白名单、try/catch、启动回填、运行中禁用）；`buildZipEntries` 返回前按 `entry.name` 用 `localeCompare('zh-Hans-CN',{numeric:true,sensitivity:'base'})` 稳定排序，`manifest.json`/`manifest-*.json` 固定末尾不参与排序，manifest 新增 `zipEntrySort` 字段；默认 `order` 与 v1.23 ZIP 字节顺序等价，change 后调用 `buildZipLink()` 重建预构建 blob。
6. **版本标识**：主文件 `v1.24.0` 实际出现 9 处（`#appVersion`、运行历史、collectConfig/exportConfig fallback 及新增文案等），残留 `v1.23.0` 仅 1 处刻意保留的 CSS 历史注释；zh/en 文案同步新增。

## 三、验证命令与真实结果摘要

- **静态检查**：`python3 upgrade-versions/versions/v1.24.0/static-check.py` → `=== STATIC CHECK PASS ===`；14 个内联 `<script>` 块全部 `node --check` 通过；真实标签外部 http(s) 引用 0（唯一 `link` 为内联 data URI 图标）；68 个关键符号齐全；`v1.24.0 occurrences: 9; residual v1.23.0: 1; residual v1.22.0: 0`；`details metadata present: True`、`zipEntrySort select present: True`。证据：`static-check-output.txt`。
- **专项 E2E**：`python3 upgrade-versions/versions/v1.24.0/e2e-v124-output-queue-guard.py` → **32/32 passed**（V 版本/离线/无 pageerror 3、P 页范围 6、M 元数据 6、I 体检定位 5、U 全局异常 5、Z ZIP 排序 7），无 pageerror、无外部请求。证据：`e2e-v124-output.txt`。
- **全量回归**（脚本复制自 v1.23 归档到 `/tmp/v124-regression/`，仅在 /tmp 副本适配版本断言 `v1.23.0→v1.24.0` 与 OUT 目录，未改历史归档）：
  - smoke：`SMOKE_TEST_PASSED`（含协作式取消段）；
  - edge 边界：`total=4 passed=4 failed=0`；
  - v1.16 主回归：`total=34 passed=34 failed=0`；
  - v1.19 随机密码：`total=38 passed=38 failed=0`；
  - v1.20 权限重构：`total=41 passed=41 failed=0`。
  - edge/v116/v119/v120 合计 117 项断言 + smoke 全部通过。证据：`regression/*-output.txt`。
- **测试环境**：Node v22.23.4、Python 3.12.11、Playwright + Chromium（`/usr/local/bin/chromium`，headless，`--no-sandbox --disable-dev-shm-usage`）、pypdf/pikepdf/reportlab。
- **测试驱动修复（真实过程）**：① 专项 E2E 初版 27 项 25 通过，2 个 FAIL 为测试脚本缺陷（M 组未展开 `<details>` 致 fill 超时，改为先点 summary；U 组合成 `PromiseRejectionEvent` 缺 `promise` 成员，补 `Promise.resolve()`）；② 修测试后 32 项中 30 通过，剩余 M-keywords/M-producer 2 个 FAIL 定位为产品代码 G05b 缺陷——内联 pdf-lib `setKeywords` 期望数组且内部 `join(" ")`，原传字符串抛错，且 keywords 与 `setProducer('')` 同处一个 try，异常跳过 Producer 清理；修复为 keywords 数组化、各字段独立 try/catch、`setProducer('')` 独立 try，最终 32/32。③ 实施期补强 G21：`#zipEntrySort` change 后重建 `buildZipLink()`、`#pdfPageRange` input/change 显式 `validate()+updateRunState()`；修正后从 v1.23.0 干净备份重跑 38 组事务补丁。
- 加密夹具 `/tmp/pdf-encrypt-check/sample-text.pdf` 跨天被清理，已用 reportlab 重建等价单页样本后 edge/v116 通过；属测试环境恢复，非产品缺陷。本版 E2E 显式 none 加密，未产生真实随机密码，测试输出无密码明文。

## 四、产物路径

- 工作主文件（最新成功版本）：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 版本化 HTML：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool_v1.24.0.html`
- 版本目录：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.24.0/`（含 upgrade-plan.md、implementation-notes.md、verification-report.md、manifest.json、本 README、专项 E2E 脚本与输出、static-check 脚本与输出、evidence/apply-v124.py、regression/、code-snapshot.tar.gz）
- 根目录 README 入口：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/readme-（v1.24.0）.md`

## 五、回滚方式

- 用 v1.23.0 版本化副本覆盖主文件即可回滚：`pdf-watermark-tool_v1.23.0.html`（SHA-256 `fbf2128731fe988536ebf20d0a91c80f8ebe94c7f10ee27e728fd1effa86d245`，3,428,838 字节）复制为 `pdf-watermark-tool.html`。
- 或使用 `upgrade-versions/versions/v1.24.0/code-snapshot.tar.gz` 之外的 v1.23.0 版本目录/快照恢复；v1.24.0 版本目录与快照一经 record 不可变。
- 本版本为纯前端单文件改动，无数据库/服务端迁移；新增 localStorage 键 `wb-image-pdf-zip-sort-v1`、`wb-image-pdf-page-range-v1`、`wb-image-pdf-metadata-v1` 均为纯偏好，旧版本忽略，回滚无需额外清理。

## 六、已知问题 / 遗留限制

- **B 协作式取消确定性 pending 慢夹具 E2E 继续顺延至 v1.25**：本轮 smoke 取消段（1200ms 慢夹具 + 协作式停止，断言“已停止”、0 失败行、无 pageerror）已真实通过；独立可控 pending Promise 夹具边际价值有限且有悬挂稳定性风险，不强行新增。
- 未做每文件独立水印（perFile=0，范围过大）、统一纸张 A4/Letter 与水印坐标百分比自适应（版式风险高）、ZIP 加密（既有安全边界）、系统主题跟随（与 v1.18 默认浅色决策冲突）；落选 W/S/Kbd/Big 详见第一节评分表。
- 既有边界延续：图片型 PDF 文字不可选，不能阻止 OCR/截图/图像编辑；浏览器端 pdf-lib 权限密码静默忽略（UI 已说明）；PDF 元数据为全新栅格化文档的可选字段，不继承/清理源 PDF 元数据。
- **本地 Windows F 盘备份状态：成功（success）**。云端归档完成后切换至本地电脑 MYREMOTEPC（PowerShell 7.6.4），目标目录 `F:\我的小程序\pdf-watermark-tool`；`pdf-watermark-tool_v1.24.0.html` 经 `Get-FileHash -Algorithm SHA256` 校验为 `47B79FB944EFE554C92E3FA2F0DC4184AAC79049F3B1FE4E701E3259E745F15A`（3,452,077 字节，与云端 sha256sum 一致）；验证报告、实施记录、manifest 备份至 `F:\我的小程序\pdf-watermark-tool\v1.24.0-reports\`；本 README 随最终版备份至 F 盘根目录并以 Get-FileHash 校验，完整文件清单、字节数与 SHA-256 见 `upgrade-versions/run-log.json` 当次 run 的 `local_backup`。本地备份为副本，回滚优先使用云端版本目录或版本化 HTML。

## 七、离线单文件与文件不上传约束确认

- 本版本保持单文件 HTML、原生 JS、CSS/JS/图标全部内联，零真实外部 `<script src>/<link href=http>`（静态检查实测 0），file:// 双击可用，默认零外部网络依赖。
- 不引入服务端、账号、付费 API 或构建步骤；文件仅在本地浏览器处理，不上传。
- 未执行 git push、生产/公开发布、删除用户数据、支付、凭据修改或对外消息发送；未在日志/报告/README 中写入密码、Cookie、token。
