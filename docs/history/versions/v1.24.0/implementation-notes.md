# 实施记录：v1.24.0

- 版本：v1.24.0（MINOR，向后兼容功能组合包）
- 触发：第二个 7 天周期第 3 次定时触发（cycle-local=3，全局 trigger_number=10），2026-12-08 23:00 窗口，23:28 启动。
- 基线：v1.23.0 工作主文件 `pdf-watermark-tool.html`，SHA-256 `fbf2128731fe988536ebf20d0a91c80f8ebe94c7f10ee27e728fd1effa86d245`，3,428,838 字节；与 `pdf-watermark-tool_v1.23.0.html` 同 SHA，完整未损坏，无需从快照恢复。
- 最终产物：`pdf-watermark-tool.html`（工作主文件，最新成功版）与 `pdf-watermark-tool_v1.24.0.html`（版本化副本），SHA-256 `47b79fb944efe554c92e3fa2f0dc4184aac79049f3b1fe4e701e3259e745f15a`，3,452,077 字节。
- 主题：**PDF 页面范围与输出元数据、体检可定位与全局异常兜底、ZIP 条目排序增强包**（组合实施评分最优 5 个方案 M/P/I/U/Z）。

## 一、候选发散与取舍（共 10 个候选，评分权重合计 100）

评分维度与权重：用户价值 25、可行性 20、低回归风险 15（风险越低分越高）、低维护成本 10、可测试性 10、安全合规 10、易回滚 5、工作量收益 5。

| # | 候选 | 类型 | 总分 | 结论 |
|---|---|---|---|---|
| M | 输出 PDF 元数据自定义 + Producer 清理 | 安全/实用 | 89 | 入选 |
| P | PDF 页面范围选择（指定页/区间） | 实用功能 | 89 | 入选 |
| I | 体检文案修正 + 点击定位队列行 | 体验/健壮 | 88 | 入选 |
| U | 全局未捕获异常兜底 + 脱敏诊断 | 健壮性 | 84 | 入选 |
| Z | ZIP 条目名称排序选项 | 实用效率 | 80 | 入选 |
| W | 手动密码强度实时指示 | 安全体验 | 79 | 落选：触碰加密表单 UI（v1.20 41 项回归），默认 random 模式下手动密码低频，回归成本高 |
| S | localStorage schema 版本迁移与损坏自愈 | 健壮/可维护 | 78 | 落选：读码确认 WM/NAME/HISTORY/自定义预设加载均已有 try/catch 回退、布尔键不 parse，分散容错已覆盖；统一迁移增量低、启动路径回归面大 |
| Kbd | 结果列表键盘导航（方向键/Enter） | 无障碍/体验 | 77 | 落选：v1.23 刚完成结果区 ARIA/list 语义，键盘 roving 导航小众、增量中，顺延 |
| Big | 超大文件/页数处理前预估警告 | 健壮性 | 75 | 落选：需 pdfjs 预解析页数，与体检 `pdfPages` 能力重叠，工作量收益偏低 |
| B | 协作式取消确定性 pending E2E（测试债） | 可测试性 | 74 | 落选功能名额；smoke 取消段已覆盖，独立夹具稳定性风险，继续顺延 v1.25 评估 |

> 剔除（不列为候选，避免凑数）：水印透明度/角度/布局/预设（v1.6/v1.22/v1.23 已具备）、配置导入预检、失败诊断复制、完成通知、暂停/ETA/重试/指纹/扁平化/勾选 ZIP/快捷键/拖拽上传、CSV BOM、存储写入容错、系统主题跟随、ZIP 中文编码。

入选组合说明：M/P/Z 覆盖实用与安全合规（元数据隐私、页范围效率、ZIP 组织），I/U 覆盖体验与健壮兜底（体检可操作、异常可诊断）；全部为纯前端、单文件离线、可 file:// E2E 验证、不触碰加密底层。P 与 M 同属「PDF 输出选项」子主题，I 与 U 同属「健壮性与可诊断」子主题，Z 属「批量输出组织」，构成连贯的「输出可控 + 队列可操作 + 异常可诊断」增强包。

## 二、实施方式：事务补丁 + 干净重跑

- 采用唯一字符串断言的事务补丁脚本 `evidence/apply-v124.py`：每组 old 命中数断言，任一不符即整体不写回，避免裸替换误伤。共 **38 组补丁（G01–G25，含 G23/G24 中英文 i18n 同步）**，首次运行 38 组全部命中。
- 实施中发现两处交互补强（见第四节 G21），修正补丁脚本后，从补丁前干净备份 `/tmp/v124-build/before-v124.html`（= v1.23.0，SHA `fbf21287…`）恢复工作主文件并重跑，38 组再次全部成功，保证最终主文件由 v1.23.0 一次性、可复现地变换而来。
- 补丁脚本输出字符数 `3,162,344 -> 3,183,979`（Python `len(text)` 字符数）；最终文件 UTF-8 字节数为 3,452,077（`stat -c%s`），二者口径不同，归档以字节数与 SHA-256 为准。
- 版本标识：主文件内 `v1.24.0` 实际出现 9 处（`#appVersion`、运行历史、collectConfig/exportConfig fallback、i18n/新增文案等）；残留 `v1.23.0` 仅 1 处，为刻意保留的 CSS 历史注释（static-check 已确认 `residual v1.23.0: 1` 且 `residual v1.22.0: 0`）。

## 三、五项入选方案落地细节

### M 输出 PDF 元数据自定义 + Producer 清理（89 分）

- 输出选项区新增原生 `<details class="metadata-details">` 折叠组「输出 PDF 元数据（可选）」：`#metaTitle`、`#metaAuthor`、`#metaSubject`、`#metaKeywords`（单行 input，maxlength=120）与 `#metaClearProducer`（复选框，默认勾选）。
- `Converter.canvasesToPdf(canvases, onProgress, metadata)` 在 `doc.save()` 前写入：非空 title/author/subject 调用对应 setter；keywords 拆为数组后 `doc.setKeywords(kwArr)`；`clearProducer !== false` 时 `doc.setProducer('')` 覆盖 pdf-lib 新建文档默认写入的 Producer 标识。
- 元数据随最终 bytes 进入加密流程（加密库不改元数据字典，v1.16/v1.19/v1.20 回归兜底通过）。
- 持久化到 `wb-image-pdf-metadata-v1`（JSON，try/catch、字段截断、非法回退默认），启动回填，输入/勾选变更即保存；zh/en 文案同步。
- 定位澄清：输出 PDF 由 `PDFDocument.create()` 全新栅格化生成，**不继承源 PDF 元数据**，本方案是「可选归档元数据 + 清除生成工具标识」，未夸大“清理源文件元数据”。

### P PDF 页面范围选择（89 分）

- DPI 字段附近新增 `#pdfPageRange` 文本输入（placeholder「全部页；可填 1-3,5」）+ `#err-pdfPageRange` + 提示「仅对 PDF 生效；留空处理全部页」。
- converter 新增 `parsePageRange(range, total)` 与 `pageInRange(i, parsed)`：空/`all`=全部；`1-3,5,7-9` 逗号/空格分隔；段内 `start<=end`、数字 ≥1；越界（start>total）在处理时抛友好中文错误，不冒充成功。`pdfToCanvases(file,dpi,onProgress,pageRange)` 循环内跳过未选中页；`fileToCanvases` 透传（仅 pdf 分支）。
- `readOpts()` 解析 `opts.pageRange`；`processFileItem` 正式处理透传 `fileToCanvases(item.file, opts.dpi, null, opts.pageRange)` 与 `canvasesToPdf(canvases, null, opts.metadata)`；**水印预览 `updateSample` 显式传 `null` 页范围**，预览始终展示完整首页/示例，不受页范围影响。
- `validate()` 增加格式校验（非法字符/倒置区间 → `err.pageRangeInvalid`，阻断生成）；`ERR_FIELD_MAP` 与 `errEls` 接入；持久化 `wb-image-pdf-page-range-v1`（文本 trim，≤80 字符）；运行中禁用；非 PDF（docx/xlsx/图片）忽略该设置。

### I 体检文案修正 + 点击定位队列行（88 分）

- 数据模型：`inspectQueue` 中 `row` 增加 `fileId: item.id`；解析错误仍写 `row.warning`，重复内容提示改写独立字段 `row.notice`，不再被 `queue.warning`（“解析失败：{msg}”）前缀误导。
- 渲染：文件体检行 `li` 加 `data-file-id`，非运行中且有 fileId 时加 `is-locatable`/`role=button`/`tabindex=0`/`aria-label`；meta 区分 warning（套前缀）与 notice（直接显示并加 `is-notice` 样式），并存时拼接。
- 定位：新增 `locateQueueFile(fileId)`，在 `#fileList .file-item[data-id="..."]` 中查找，`scrollIntoView({behavior:'smooth',block:'center'})` + 临时 `queue-locate-flash` 高亮动画（约 1.8s 移除）+ focus；目标被搜索/筛选过滤时 `setStatus` 友好提示，不报错。点击或 Enter/Space 触发（事件委托在 `#queueHealthList`）。
- 重复组汇总项新增 `#queueLocateDupBtn`「定位首个重复文件」，定位到同 fingerprint 的首个 fileId。
- **只做滚动/高亮/聚焦，绝不删除/移动/重命名文件**；zh/en 文案同步。

### U 全局未捕获异常兜底 + 脱敏诊断（84 分）

- 新增独立容器 `#globalErrorGuard`（插入到 engineReady 专用的 `#globalError` 之后，互不干扰）：默认 hidden，含友好提示文本、「复制诊断」「关闭」按钮。
- `initGlobalErrorGuard()` 注册 `window.addEventListener('error', ...)`（过滤无 message 的资源加载错误、不 preventDefault）与 `unhandledrejection`；归一化错误名/message/stack，同类消息 3s 节流计数；普通用户只看到友好提示，不暴露堆栈。
- `buildGlobalDiagnostic(err)` 输出版本号、ISO 时间、UA（截断 200 字符）、错误类型、message、stack 前 1200 字符；**不含文件名、文件内容、密码/Cookie/token**（random 密码仅存内存 `randomPwStore`，诊断不读取）；复制复用既有 `copyTextToClipboard`。
- 启动序列尽早调用 `initGlobalErrorGuard()`；zh/en 文案同步；不阻断主流程（各业务 try/catch 已处理的错误不会冒泡，本兜底仅覆盖漏网异常）。

### Z ZIP 条目名称排序选项（80 分）

- `#zipFlatDir` 字段后新增 `#zipEntrySort` 下拉：`order` 生成顺序（默认）/`nameAsc` 名称 A–Z/`nameDesc` 名称 Z–A；持久化 `wb-image-pdf-zip-sort-v1`（白名单 3 值、try/catch、启动回填、change 保存），运行中禁用。
- `buildZipEntries(results, options)` 返回前排序：`order` 严格保持现状；`nameAsc/nameDesc` 按条目 ZIP 内路径 `entry.name` 用 `localeCompare('zh-Hans-CN',{numeric:true,sensitivity:'base'})` 稳定排序；`manifest.json`/`manifest-*.json` 始终固定在条目末尾（不参与名称排序）。
- manifest 对象新增 `zipEntrySort` 字段可追溯；默认 `order` 时 ZIP 字节顺序与 v1.23 等价（向后兼容）。

## 四、实施中的修复与偏差（真实记录）

1. **G21 交互补强（Z/P 控件事件）**：初版补丁只绑定了 `#zipEntrySort` 的持久化 change，但 `#zipBtn` 使用生成时预构建的 blob，change 后若不重建 `buildZipLink()`，排序不会反映到下载包；同时 `#pdfPageRange` 不在既有通用 validate 绑定列表，输入后不会即时清错/刷新运行态。修正补丁脚本 G21：`#zipEntrySort` change 后调用 `buildZipLink()` 重建预构建 blob；`#pdfPageRange` 的 input/change 显式调用 `validate()` 与 `updateRunState()`。修正后从干净备份重跑全部 38 组。
2. **G05b 元数据写入缺陷（产品代码，E2E 驱动修复）**：专项 E2E 首跑后 M 组 `keywords` 与 `producer` 两个断言失败。用 Python 提取内联 pdf-lib（minified 单行）核实真实签名：
   - `setKeywords=function(t){On(t,"keywords",[Array]); ... this.getInfoDict().set(e,Yo.fromText(t.join(" ")))}`：**期望数组**，内部 `t.join(" ")`；原实现传字符串 `"k1,k2"` 会因类型校验/无 `join` 抛错。
   - `setProducer=function(t){On(t,"creator",["string"]); ...}`：期望 string；`PDFDocument.create()` 内部预设默认 `Producer = "pdf-lib (https://github.com/Hopding/pdf-lib)"`，必须显式 `setProducer('')` 覆盖。
   - 原 G05b 把 title/author/subject/keywords/setProducer 放在**同一个 try**，keywords 抛错被 catch 吞掉并跳过其后的 `setProducer('')`，导致 title/author/subject 成功而 keywords 为空、Producer 未清空。
   - 修复：keywords 按 `[,，;；\s]+` 拆分为数组（每项 trim、截断 60 字符、最多 20 项）后传入；title/author/subject/keywords 各字段独立 try/catch（单点失败不阻断其余字段）；`setProducer('')` 独立 try。修复后 E2E 断言 `keywords='k1 k2'`、`producer=''` 通过。
3. **专项 E2E 测试脚本自身两处缺陷（非产品问题，已修）**：① M 组 `#metaTitle` 位于未展开的 `<details>` 内，Playwright `fill` 超时，改为先 `page.click('.metadata-details > summary')` 展开；② U 组合成 `PromiseRejectionEvent` 缺少必需的 `promise` 成员，补 `promise: Promise.resolve()`。修复测试脚本并补齐断言后，专项由 30/32 推进到修复产品代码后的 32/32。

## 五、范围控制与遗留

- **B 协作式取消确定性 pending 慢夹具 E2E**：v1.22/v1.23 连续顺延，本轮继续以 smoke 取消段（1200ms 慢夹具 + 协作式停止）真实通过为证据，不强行引入有悬挂/稳定性风险的独立 pending 夹具；继续顺延 v1.25 评估，不伪造通过。
- 落选 W/S/Kbd/Big 见第一节评分表；未做每文件独立水印（perFile=0，范围过大）、统一纸张 A4/Letter 与水印坐标百分比自适应（版式风险高）、ZIP 加密（既有安全边界）、系统主题跟随（与 v1.18 默认浅色决策冲突）。
- 未改动 AES-256/权限位/随机 owner 密码底层；本版本不新增任何密码持久化；E2E 显式 none 加密，未产生真实随机密码。
- 项目无 Git 仓库（历史 manifest 的 git.commit/tag 均为空），按技能要求使用 `version_store.py snapshot` 生成源码快照，不执行 git push。
- 未修改 `upgrade-versions/` 下任何历史版本目录；全量回归脚本仅在 `/tmp/v124-regression/` 副本适配版本号与输出目录。

## 六、验证概览（详见 verification-report.md）

- 静态检查 `static-check.py`：PASS（14 个内联 script 块 `node --check` 全过；真实标签外部 http(s) 引用 0；68 个关键符号齐全；v1.24.0 9 处、残留 v1.23.0 仅 1 处 CSS 注释；details/select 结构正确）。
- 专项 E2E `e2e-v124-output-queue-guard.py`：**32/32 passed**（V 版本/离线/无 pageerror，P 页范围 6 项，M 元数据 6 项，I 体检定位 5 项，U 全局异常 5 项，Z ZIP 排序 7 项）。
- 全量回归（/tmp 副本，未改历史归档）：smoke `SMOKE_TEST_PASSED`（含协作式取消段）、edge 4/4、v1.16 主回归 34/34、v1.19 38/38、v1.20 41/41，合计 117 项断言 + smoke 全部通过。

## 七、归档、回滚与安全约束

- 版本目录：`upgrade-versions/versions/v1.24.0/`（upgrade-plan.md、implementation-notes.md、verification-report.md、manifest.json、全角 `readme-（v1.24.0）.md`、专项 E2E 脚本与输出、static-check 脚本与输出、evidence/apply-v124.py、regression/、code-snapshot.tar.gz）。
- 根目录双写：`pdf-watermark-tool_v1.24.0.html` 与 `readme-（v1.24.0）.md`；工作主文件 `pdf-watermark-tool.html` 保持为最新成功版本。
- 回滚：用 `pdf-watermark-tool_v1.23.0.html`（SHA `fbf21287…`）覆盖 `pdf-watermark-tool.html` 即可回到 v1.23.0；新增 3 个 localStorage 偏好键均为纯偏好，旧版本忽略，回滚无需清理，无数据库/服务端迁移。
- 安全红线：单文件 HTML、原生 JS、CSS/JS/图标内联、file:// 双击可用、文件不上传、默认零外部网络依赖；不创建/修改定时任务、不 git push、不生产/公开发布、不删除用户原始文件、不支付、不改凭据、不对外发送；日志/报告/README 不含任何密码、Cookie、token。
