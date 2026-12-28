# 图片型PDF水印工具_离线版 v1.24.0 升级方案

- 基线：v1.23.0（工作主文件 `pdf-watermark-tool.html`，SHA-256 `fbf2128731fe988536ebf20d0a91c80f8ebe94c7f10ee27e728fd1effa86d245`，3,428,838 B；与 `pdf-watermark-tool_v1.23.0.html` 同 SHA，完整未损坏）。
- 日期：2026-12-08（Asia/Shanghai），23:28 启动（23:00 窗口）。
- 触发：第二个 7 天周期第 3 次定时触发（cycle-local=3，全局 trigger_number=10）；以最新成功版本 v1.23.0 为基线，不回退、不覆盖历史版本。
- 主题：**PDF 页面范围与输出元数据、体检可定位与全局异常兜底、ZIP 条目排序增强包**（组合实施评分最优 5 个方案 M/P/I/U/Z，强相关项合并为同一版本主题，逐项可运行、可验证）。

## 1. 目标与范围

### 1.1 必做（In Scope，5 个入选方案，按总分排序）

1. **M 输出 PDF 元数据自定义与生成标识清理**（安全/实用，89 分）
   - 现状核实：输出 PDF 由 `Converter.canvasesToPdf` 用 `PDFDocument.create()` 全新栅格化生成，**不继承源 PDF 的 title/author 等元数据**；pdf-lib 新建文档默认写入 Producer（pdf-lib 标识），其余字段为空。因此本方案定位为「可选归档元数据 + 清除生成工具标识」，不夸大“清理源文件元数据”。
   - 在输出选项区新增原生 `<details>` 折叠组「输出 PDF 元数据（可选）」：标题 `#metaTitle`、作者 `#metaAuthor`、主题 `#metaSubject`、关键词 `#metaKeywords`（均为单行 input，maxlength=120），以及复选框 `#metaClearProducer`（默认勾选，清除 pdf-lib Producer 标识）。
   - `Converter.canvasesToPdf(canvases, onProgress, metadata)` 在 `doc.save()` 前：非空字段调用 `doc.setTitle/setAuthor/setSubject/setKeywords`；`clearProducer !== false` 时 `doc.setProducer('')`。元数据随最终 bytes 进入加密流程（加密库不改元数据字典，回归 v1.16/v1.19/v1.20 兜底）。
   - 持久化到 `wb-image-pdf-metadata-v1`（JSON，try/catch、字段截断、非法回退默认）；启动回填；输入/勾选变更即保存。
   - 纯前端、无外部资源；zh/en 文案同步。

2. **P PDF 页面范围选择（仅处理指定页/页码区间）**（实用功能，89 分）
   - 现状核实：`Converter.pdfToCanvases` 逐页 `for i=1..total` 渲染全部页，`canvasesToPdf` 按 canvas 数组逐页 addPage；过滤 canvas 即输出只含选中页，链路干净。
   - DPI 字段附近新增 `#pdfPageRange` 文本输入（placeholder「全部页；可填 1-3,5」）+ `#err-pdfPageRange` + 提示「仅对 PDF 生效；留空处理全部页」。
   - converter 新增 `parsePageRange(range, total)` 与 `pageInRange(i, parsed)`：支持空/`all`=全部；`1-3,5,7-9` 逗号/空格分隔；段内 `start<=end`、数字 ≥1；越界（start>total）在处理时抛友好中文错误（不冒充成功）。`pdfToCanvases(file,dpi,onProgress,pageRange)` 循环内跳过未选中页；`fileToCanvases` 透传（仅 pdf 分支）。
   - `readOpts()` 解析 `opts.pageRange`；`processFileItem` 正式处理调用透传；**水印预览 `updateSample` 的 `fileToCanvases(first.file,...)` 显式传 `null`，预览始终展示完整首页/示例，不受页范围影响**。
   - `validate()` 增加格式校验（非法字符/倒置区间 → `err.pageRangeInvalid`，阻断生成）；`ERR_FIELD_MAP` 与 `errEls` 接入；持久化 `wb-image-pdf-page-range-v1`（文本，trim，≤80 字符）；运行中禁用。
   - 非 PDF（docx/xlsx/图片）忽略该设置（UI 提示仅 PDF 生效）。

3. **I 体检文案修正 + 点击定位队列行**（体验/健壮，88 分）
   - 现状核实：i18n `queue.warning` zh=`解析失败：{msg}`（i18n.js 389）/en=`Inspection failed: {msg}`（834）；`renderQueueHealth` 对所有 `row.warning` 套该前缀（app.js 2557）。但 `inspectQueue` 重复内容追加（2622-2627）把“内容重复…”也写入 `row.warning`，导致“解析失败：内容重复…”误导（v1.23 遗留）。
   - 数据模型：`inspectQueue` 中 `row` 增加 `fileId: item.id`（items 与 state.files 同序，2572-2598）；解析错误仍写 `row.warning`；重复提示改写独立字段 `row.notice`（不再污染 warning）。
   - 渲染：文件体检行 `li` 加 `data-file-id`、非运行中且有 fileId 时加 `is-locatable`/`role=button`/`tabindex=0`/`aria-label`；meta 区分：`warning`（解析错误）套 `queue.warning` 前缀，`notice`（重复提示）直接显示并加 `is-notice` 样式，两者并存时“解析失败：…；重复提示”拼接。
   - 定位：新增 `locateQueueFile(fileId)`：在 `#fileList .file-item[data-id="..."]` 中查找，`scrollIntoView({behavior:'smooth',block:'center'})` + 临时 `queue-locate-flash` 高亮动画（约 1.8s 移除）+ focus；找不到（被搜索/筛选过滤）时 `setStatus` 友好提示，不报错。点击或 Enter/Space 触发（事件委托在 `#queueHealthList`）。
   - 重复组汇总项（duplicateLi）非运行中新增「定位首个重复文件」按钮 `#queueLocateDupBtn`，定位到 `state.queueHealth.items` 中首个同 fingerprint 的 fileId。
   - **只做滚动/高亮/聚焦，绝不删除/移动/重命名文件**；zh/en 文案同步。

4. **U 全局未捕获异常兜底与脱敏诊断**（健壮性，84 分）
   - 现状核实：`#globalError` 是 `<p role="alert" hidden>`（body 435），当前仅 `engineReady`（1908-1920）在引擎缺失时使用；无 `window.onerror`/`unhandledrejection` 监听（grep 0）。
   - 新增独立容器 `#globalErrorGuard`（插入到 `#globalError` 之后，与 engineReady 专用的 `#globalError` 互不干扰）：默认 hidden，含消息文本、「复制诊断」「关闭」按钮。
   - `initGlobalErrorGuard()`：注册 `window.addEventListener('error', ...)`（过滤无 message 的资源加载错误、不 preventDefault）与 `unhandledrejection`；归一化错误名/message/stack，同类消息 3s 节流计数；显示友好中文提示（不暴露堆栈给普通用户）。
   - 诊断文本 `buildGlobalDiagnostic(err)`：版本号、ISO 时间、UA（截断 200 字符）、错误类型、message、stack 前 1200 字符；**不含文件名、文件内容、密码/Cookie/token**（本工具 random 密码仅存内存 `randomPwStore`，诊断不读取）；复制复用既有 `copyTextToClipboard`（3236）。
   - 启动序列尽早调用 `initGlobalErrorGuard()`；zh/en 文案同步；不阻断主流程（各业务 try/catch 已处理的错误不会冒泡，本兜底仅覆盖漏网异常）。

5. **Z ZIP 条目名称排序选项**（实用效率，80 分）
   - 现状核实：`buildZipEntries(results, options)`（3152-3199）是全部/选中 ZIP 的统一入口（`buildZipLink` 3213、`buildSelectedZipLink` 1426 均经此）；当前 `return Object.keys(entryMap).map(...)`（3198）按插入顺序（结果顺序 + manifest）。
   - `#zipFlatDir` 字段后新增 `#zipEntrySort` 下拉：`order` 生成顺序（默认）/`nameAsc` 名称 A–Z/`nameDesc` 名称 Z–A；持久化 `wb-image-pdf-zip-sort-v1`（白名单 3 值、try/catch、启动回填、change 保存），运行中禁用（与 resultSort 一致）。
   - `buildZipEntries` 返回前排序：`order` 严格保持现状；`nameAsc/nameDesc` 按条目 ZIP 内路径 `entry.name` 用 `localeCompare('zh-Hans-CN',{numeric:true,sensitivity:'base'})` 稳定排序；`manifest.json`/`manifest-*.json` 始终固定在条目末尾（不参与名称排序），避免清单被插到中间。
   - manifest 对象新增 `zipEntrySort` 字段（可追溯）；默认 `order` 时 ZIP 字节顺序与 v1.23 等价（向后兼容，回归兜底）。

### 1.2 配套测试债（不占 5 方案名额，轻量评估）

- **B 协作式取消确定性 pending 慢夹具 E2E（v1.22/v1.23 连续顺延）**：v1.23 已用 smoke 取消段（1200ms 慢夹具 + 协作式停止）真实通过；独立可控 pending Promise 夹具边际价值有限且有 pending 释放/悬挂稳定性风险。本轮继续以 smoke 取消段为验证证据，**不强行新增不稳定夹具**；若专项 E2E 有余量可尝试，不稳定则如实顺延 v1.25，不伪造通过。

### 1.3 不做（Out of Scope，避免扩散）

- 不做每文件独立水印（perFile=0，范围过大，继续顺延）、统一纸张 A4/Letter 与水印坐标百分比自适应（版式风险高，顺延）、ZIP 加密（既有安全边界）、系统主题跟随（与 v1.18 默认浅色决策冲突，剔除）。
- 不做 S 统一存储 schema 迁移：读码确认 WM/NAME/HISTORY/自定义预设加载均已有 try/catch 回退（app.js 752/1051/1256/783），7 个布尔偏好不 parse，损坏自愈已被分散容错覆盖；统一版本键增量低且改动启动加载路径回归面大，本轮落选（见评分表）。
- 不改变 AES-256/权限位/随机 owner 密码底层实现（v1.20 41/41、v1.21 17/17、v1.22/v1.23 回归全绿）；本版本不新增任何密码持久化。
- 不修改 `upgrade-versions/` 下任何历史版本目录（v1.23 及以前归档不可变）；回归仅在 `/tmp/v124-build/` 副本适配。
- 不创建/修改定时任务、不 git push、不发布、不删除用户数据、不对外发送。

## 2. 候选发散与统一评分（10 项，权重合计 100）

评分维度与权重：用户价值 25、可行性 20、低回归风险 15（风险越低分越高）、低维护成本 10、可测试性 10、安全合规 10、易回滚 5、工作量收益 5（风险/成本/难度类按越低越好计分）。

| # | 候选 | 类型 | 用户价值25 | 可行性20 | 低风险15 | 低维护10 | 可测试10 | 安全10 | 易回滚5 | 工作量5 | 总分 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M | 输出 PDF 元数据自定义 + Producer 清理 | 安全/实用 | 17 | 19 | 14 | 9 | 10 | 10 | 5 | 5 | **89** | 入选 |
| P | PDF 页面范围选择（指定页/区间） | 实用功能 | 22 | 18 | 13 | 8 | 9 | 10 | 5 | 4 | **89** | 入选 |
| I | 体检文案修正 + 点击定位队列行 | 体验/健壮 | 15 | 19 | 15 | 10 | 9 | 10 | 5 | 5 | **88** | 入选 |
| U | 全局未捕获异常兜底 + 脱敏诊断 | 健壮性 | 16 | 18 | 14 | 8 | 9 | 10 | 5 | 4 | **84** | 入选 |
| Z | ZIP 条目名称排序选项 | 实用效率 | 12 | 18 | 13 | 9 | 9 | 10 | 5 | 4 | **80** | 入选 |
| W | 手动密码强度实时指示 | 安全体验 | 14 | 17 | 12 | 8 | 9 | 10 | 5 | 4 | 79 | 落选：触碰加密表单 UI（v1.20 41 项回归），默认 random 模式下手动密码低频，回归成本高 |
| S | localStorage schema 版本迁移与损坏自愈 | 健壮/可维护 | 11 | 18 | 13 | 8 | 9 | 10 | 5 | 4 | 78 | 落选：读码确认各 JSON 加载已 try/catch 回退、布尔键不 parse，分散容错已覆盖；统一迁移增量低、启动路径回归面大 |
| Kbd | 结果列表键盘导航（方向键/Enter） | 无障碍/体验 | 13 | 16 | 13 | 8 | 8 | 10 | 5 | 4 | 77 | 落选：v1.23 刚完成结果区 ARIA/list 语义，键盘 roving 导航小众、增量中，顺延 |
| Big | 超大文件/页数处理前预估警告 | 健壮性 | 14 | 14 | 13 | 8 | 8 | 10 | 5 | 3 | 75 | 落选：需 pdfjs 预解析页数，与体检 `pdfPages` 能力重叠，工作量收益偏低 |
| B | 协作式取消确定性 pending E2E（测试债） | 可测试性 | 9 | 14 | 15 | 8 | 10 | 10 | 5 | 3 | 74 | 落选功能名额；smoke 取消段已覆盖，独立夹具稳定性风险，继续顺延 v1.25 评估 |

> 剔除（不列为候选，避免凑数）：水印透明度/角度/布局/预设（v1.6/v1.22/v1.23 已具备）、配置导入预检（`importPreflight/importIssueList` 已具备）、失败诊断复制（v1.9）、完成通知（v1.15）、暂停/ETA/重试/指纹/扁平化/勾选 ZIP/快捷键/拖拽上传（均已具备）、CSV BOM、存储写入容错、系统主题跟随、ZIP 中文编码。

入选组合说明：M/P/Z 覆盖实用与安全合规（元数据隐私、页范围效率、ZIP 组织），I/U 覆盖体验与健壮兜底（体检可操作、异常可诊断）；全部为纯前端、单文件离线、可 file:// E2E 验证、不触碰加密底层。P 与 M 同属「PDF 输出选项」子主题，I 与 U 同属「健壮性与可诊断」子主题，Z 属「批量输出组织」，整体构成连贯的「输出可控 + 队列可操作 + 异常可诊断」增强包。

## 3. 精确改动设计（实施时以唯一字符串断言补丁，禁止裸替换）

> 行号以 `grep -n`/Read 为准（Python `splitlines()` 与 grep 存在特殊换行偏移，禁止用其行号定位）；补丁脚本 `evidence/apply-v124.py` 记录每组命中数，任一不符即整体不写回（事务保护）。

- P01 版本号：主文件内 `v1.23.0` 共 5 处（CSS 注释 1 + `#appVersion` 1 + 3 处 fallback：recordRunHistory/buildZipEntries manifest/另一处）全部替换为 `v1.24.0`（期望命中 5）。
- P02 converter 页范围：`pdfToCanvases(file, dpi, onProgress)` 增 `pageRange` 参；新增 `parsePageRange/pageInRange`；逐页循环内跳过未选中页；`fileToCanvases` 增参并透传 pdf 分支。
- P03 converter 元数据：`canvasesToPdf(canvases, onProgress)` 增 `metadata` 参；`doc.save()` 前应用 setTitle/setAuthor/setSubject/setKeywords/setProducer('')。
- P04 HTML 控件：DPI 区后插 `#pdfPageRange`+`#err-pdfPageRange`；加密区后插 `<details>` 元数据组（4 input + `#metaClearProducer`）；`#zipFlatDir` 后插 `#zipEntrySort`。
- P05 CSS：新增 `.pdf-page-range-field/.metadata-details/.zip-sort-field/.queue-health-item.is-locatable/.queue-locate-flash/@keyframes queueLocateFlash/.global-error-guard`，全部使用既有 CSS 变量（`--sheet/--rule/--ink/--seal/--paper`），深色模式由变量自动适配。
- P06 el 缓存：`var el = {...}` 内新增 `pdfPageRange/errPdfPageRange/metaTitle/metaAuthor/metaSubject/metaKeywords/metaClearProducer/zipEntrySort/globalErrorGuard`。
- P07 state：新增 `zipEntrySort:'order'`；页范围/元数据以独立偏好键持久化（不强制进 state，collect 时读 DOM）。
- P08 偏好：`ZIP_ENTRY_SORT_STORAGE_KEY='wb-image-pdf-zip-sort-v1'`、`PAGE_RANGE_STORAGE_KEY='wb-image-pdf-page-range-v1'`、`PDF_METADATA_STORAGE_KEY='wb-image-pdf-metadata-v1'`，各配 load/save（白名单/trim/截断/try-catch）；启动序列回填 `#zipEntrySort/#pdfPageRange/元数据控件`。
- P09 readOpts：return 增加 `pageRange`（解析结果对象或 null）与 `metadata`（collectMetadataSettings）。
- P10 validate：`pdfPageRange` 格式校验 + `ERR_FIELD_MAP`/`errEls` 接入；元数据字段 collect 时截断不阻断。
- P11 processFileItem 透传：`fileToCanvases(item.file, opts.dpi, null, opts.pageRange)`、`canvasesToPdf(canvases, null, opts.metadata)`；预览调用显式 `null` 页范围。
- P12 Z 排序：`buildZipEntries` 返回前按 `state.zipEntrySort` 排序（manifest 固定末尾）；manifest 增 `zipEntrySort`。
- P13 I 体检：row 增 `fileId`；重复提示改 `row.notice`；renderQueueHealth 文件行可点击定位 + 重复组定位按钮；新增 `locateQueueFile`；事件委托绑定。
- P14 U 全局异常：新增 `initGlobalErrorGuard/buildGlobalDiagnostic`，独立 `#globalErrorGuard` 容器，启动调用；复制复用 `copyTextToClipboard`。
- P15 i18n：zh/en 同步新增 pageRange/metadata/zipSort/queue.locate/globalError 键，键集合一致。
- P16 归档：record 后更新全角 README、INDEX、CHANGELOG、根 README、run-log、schedule-plan、code-snapshot。

## 4. 验收标准

### 4.1 专项 E2E `e2e-v124-output-queue-guard.py`（Playwright + Chromium，file://，显式 none 加密）

1. **V 版本/离线**：`#appVersion==='v1.24.0'`；无真实外部 http(s) 请求；除测试主动注入的预期错误外无 pageerror。
2. **P 页范围**：reportlab 生成 3 页 PDF 上传；填 `1-2` 生成，pypdf 读输出页数=2；填非法 `abc` 与越界 `99` 分别断言校验拦截/友好失败且不冒充成功；留空生成 3 页（全部）。
3. **M 元数据**：填 title/author/subject/keywords 生成 none 加密 PDF，pypdf 读 metadata 与输入一致；默认 `clearProducer` 勾选时 producer 为空/不含 pdf-lib；不填自定义字段时不报错。
4. **I 体检定位**：上传字节相同的 dup-a/dup-b + 一个不同文件，体检后重复项 meta 不含“解析失败：”前缀且含“内容重复”；点击体检文件行（或重复组定位按钮）后对应 `.file-item` 出现 flash 高亮 class（或 scrollIntoView 被调用）；点击后 `#fileList .file-item` 行数不变（不删文件）。
5. **U 全局异常**：`page.evaluate` 注入 `ErrorEvent('error',{message:'v124-test-boom'})` 与 `Promise.reject(new Error('v124-test-reject'))`，断言 `#globalErrorGuard` 可见、含友好文案、复制按钮存在；诊断文本生成函数输出含版本与错误类型、不含密码/文件内容（none 模式无密码）。
6. **Z ZIP 排序**：生成名称可区分的 ≥3 个结果，选 `nameAsc` 构建 ZIP，Python zipfile 读条目名断言升序；`order` 默认保持生成顺序；`manifest.json` 位于条目末尾且含 `zipEntrySort` 字段。
7. 全程无外部请求；E2E 不打印/归档真实随机密码（显式 none）。

### 4.2 全量回归（/tmp 副本适配，不改 upgrade-versions 历史归档）

- 静态：全部内联 `<script>` 块 `node --check` 通过；零外部 http(s) script/link；HTMLParser 静态检查；版本号 5 处 v1.24.0、残留 v1.23.0 运行值 0 处（CSS 历史注释除外，实施时确认）。
- smoke（v1.21 脚本副本，版本断言改 v1.24.0，取消段沿用）、edge 4/4、v1.16 主回归 34/34、v1.19 38/38、v1.20 41/41；加密夹具 `/tmp/pdf-encrypt-check/sample-text.pdf` 若跨天丢失用 reportlab 重建（仅测试夹具，非产品改动）。

### 4.3 安全与隐私红线

- 不改动 AES-256/权限位/随机 owner 密码底层；E2E 显式 none 模式，未产生真实随机密码；含明文密码的临时产物仅落 `/tmp/v124-build/`，不归档。
- I 定位只滚动/高亮/聚焦，不删除/移动/重命名用户文件；U 诊断脱敏，不读取 randomPwStore、不含文件内容。
- 不删除用户原始文件，不 git push、不生产/公开发布、不支付、不改凭据、不对外发送。

## 5. 回滚

- 补丁前基线 `/tmp/v124-build/before-v124.html`（= v1.23.0，SHA `fbf21287…`）。
- 版本化交付副本 `pdf-watermark-tool_v1.24.0.html`；回滚用 `pdf-watermark-tool_v1.23.0.html`（SHA `fbf21287…`）覆盖主文件。
- v1.24.0 record 成功后版本目录与 code-snapshot 不可变。
- 新增 localStorage 键（`wb-image-pdf-zip-sort-v1`、`wb-image-pdf-page-range-v1`、`wb-image-pdf-metadata-v1`）均为纯偏好，旧版本忽略，回滚无需清理；无数据库/服务端迁移。

## 6. 归档与交付（record 后执行）

1. `version_store.py record v1.24.0`（脚本本轮已重读/按需重读；plan/notes/report 先写版本目录）；版本目录含 upgrade-plan.md、implementation-notes.md、verification-report.md、manifest.json、全角 `readme-（v1.24.0）.md`、专项 E2E 与脱敏 output、static-check、evidence/apply-v124.py、regression/、code-snapshot.tar.gz。
2. 全角 README 根目录与版本目录双写；CHANGELOG 顶部追加；根 README.md 同步版本表/SHA/字节/功能叙述。
3. run-log.json 追加第 10 条定时 run（trigger_number=10、cycle=2、cycle-local=3、version=v1.24.0、candidate_count=10、selected_schemes=[M,P,I,U,Z]、local_backup 记录 F 盘结果）；顶层 `completed_triggers=7` 为第一周期计数，不重置；`cycle_2.completed_count` 增至 3、`completed_trigger_numbers` 追加 10。
4. schedule-plan.json current/latest=v1.24.0、last_scheduled_run_at/version 更新；`scheduled_cycle_2` 记录第 3 次完成（不预写未来 runs）。
5. `snapshot` 重打代码快照（排除 upgrade-versions store）。
6. Windows F 盘备份：FileBatchUpload 产物 → 切 MYREMOTEPC 下载到 `F:\我的小程序\pdf-watermark-tool` → `Get-FileHash` 校验 HTML/README 与云端一致；离线/失败如实记录，不伪造。
7. present_files 交付：版本化 HTML `pdf-watermark-tool_v1.24.0.html`、全角 `readme-（v1.24.0）.md`、验证报告、实施记录。

## 7. 风险与缓解

- **P 页范围与进度/预览/导出 PNG 一致性**：过滤发生在 converter 渲染层，下游水印/合成/PNG 导出均基于过滤后 canvas 数组，天然一致；预览显式传 null 避免受影响；越界页在处理时抛友好错误而非静默输出空 PDF。
- **M 元数据 pdf-lib 兼容性**：实施时先 grep 内联 pdf-lib 确认 `setTitle/setAuthor/setSubject/setKeywords/setProducer` 存在；若 `setProducer` 不可用则降级为仅写自定义字段并在报告如实说明；默认空字段不改变既有输出（除 Producer 被清空，由 E2E pypdf 断言）。
- **Z 排序默认等价**：`order` 分支不排序、manifest 保持末尾，确保 v1.23 行为与 ZIP 字节顺序不变；nameAsc/Desc 仅在用户选择时生效。
- **U 全局监听噪声/冲突**：过滤无 message 的资源错误、同类节流、不 preventDefault；独立 `#globalErrorGuard` 容器避免与 engineReady 的 `#globalError` 冲突；诊断脱敏。
- **I 定位依赖文件行在 DOM**：被搜索/筛选过滤时目标行不存在，给出“请先清除搜索/筛选”提示，不报错；定位不改变勾选与文件。
- 定时触发环境为云主机、无登录态依赖；项目为本地文件 + 云端归档，符合离线约束。
