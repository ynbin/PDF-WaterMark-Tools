# readme-（v1.23.0）

- **版本号**：v1.23.0（MINOR，向后兼容功能）
- **触发日期**：2026-12-07（Asia/Shanghai）23:06 启动（23:00 窗口）
- **触发次数**：第二个 7 天周期第 2 次定时触发（cycle-local=2，全局 trigger_number=9）；**定时任务自动执行，非手动试运行**。
- **版本主题**：结果排序与队列去重、水印/命名录入效率、结果区无障碍增强包（组合实施 5 个入选方案）。
- **基线**：v1.22.0（SHA-256 `a9ec0f056e418d497817e0d2ea5e7ffe077381dcd33c82f81e5c2ba3bada11d6`，3,415,516 字节）。
- **最终 HTML**：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- **版本化副本**：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool_v1.23.0.html`
- **版本目录**：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.23.0/`
- **SHA-256（最终 HTML）**：`fbf2128731fe988536ebf20d0a91c80f8ebe94c7f10ee27e728fd1effa86d245`（3,428,838 字节）

---

## 一、候选创意发散与评分（共 12 个候选）

评分权重：用户价值 25、可行性 20、低回归风险 15、低维护成本 10、可测试性 10、安全合规 10、易回滚 5、工作量收益 5（风险/成本/难度类按越低越好计分）。

| 候选 | 类型 | 总分 | 结论 |
|---|---|---|---|
| A 结果列表排序 + 筛选统计联动 | 实用/效率 | **89** | 入选 |
| E 水印/命名模板占位符点击插入助手 | 创意效率 | **89** | 入选 |
| C 结果区无障碍增强（复选框名称/list 语义/live） | 无障碍 | **89** | 入选 |
| G 水印角度快捷预设条（0/45/-45/90°） | 体验/效率 | **87** | 入选 |
| F 队列体检重复内容一键去重勾选（不删文件） | 健壮/效率 | **84** | 入选 |
| K 水印文字字符计数 | 体验 | 82 | 落选：`maxlength=120` 已硬限制，计数增量低、与现有提示重叠 |
| I 体检预警项“定位到队列行” | 效率 | 79 | 落选：与 F 同属体检可操作化，F 已优先增强；顺延 |
| M 运行历史单次摘要复制 | 效率 | 78 | 落选：与结果 CSV/诊断复制重叠，独特性低 |
| D 配置导入原子校验与分段归一 | 健壮性 | 77 | 落选：合法配置导入路径稳定，提交顺序重构回归风险/性价比偏低；顺延 |
| Q ZIP 条目按名称排序选项 | 实用 | 77 | 落选：ZIP 顺序当前跟随队列、扁平化与 manifest 已完善，增量有限 |
| B 协作式取消确定性慢夹具 E2E | 可测试性 | 75 | 落选功能名额；作为 v1.22 顺延配套测试债，本轮由 smoke 取消段覆盖，独立夹具继续顺延 v1.24 |
| N 移动端结果操作触控增强 | 体验 | 70 | 落选：v1.10 触控优化、v1.18 移动浅色/布局已覆盖，增量风险中 |

> 剔除（不列为候选，避免凑数）：CSV BOM（v1.8 起 `\uFEFF` 已存在）、存储写入容错（wm/name/history 持久化均已有 try/catch）、系统主题跟随（与 v1.18“无手动选择默认浅色”既定决策冲突）、结果失败诊断复制（v1.9 已实现）、水印预览占位符渲染（v1.22 K 已实现）、ZIP 中文编码（内联 MiniZip 已处理且历史验证不乱码）。

**入选理由**：A/F/G 覆盖实用效率与健壮安全（F 只改勾选、可逆、不删数据），E 覆盖创意录入效率，C 覆盖无障碍；全部为纯前端、单文件离线、可 file:// E2E 验证、不触碰加密底层。E 与 G 同属“水印/命名录入效率”子主题，A 与 C 同属“结果区体验”子主题，整体构成连贯的「结果与队列效率 + 录入效率 + 无障碍」增强包。

## 二、关键功能与改动

1. **A 结果列表排序 + 筛选统计联动**：结果工具栏新增 `#resultSort` 下拉（生成顺序 / 名称 A–Z / 名称 Z–A / 体积从大到小 / 耗时从多到少 / 失败优先），选择持久化到 localStorage（`wb-image-pdf-result-sort-v1`）；`getVisibleResults()` 在状态+搜索筛选后按所选方式稳定排序（名称用 `localeCompare('zh-Hans-CN',{numeric,sensitivity:'base'})`）。`#resultStats` 总输出字节改为基于当前可见结果归约，筛选/排序后统计与可见列表一致；`#resultSummary` 成功/失败/跳过计数仍基于全量批次，保留批次总览语义。运行中禁用排序下拉，避免结果追加时重排困惑。
2. **E 占位符点击插入助手**：水印文字框下方新增 `{date} {time} {index} {original} {name}` 快捷 chips，PDF 命名模板下方新增 `{original} {name} {ext} {date} {time} {index} {wm}` chips；点击在光标处插入（`setRangeText`）并派发 input 事件，复用既有校验、持久化与预览刷新链路，不绕过校验。
3. **C 结果区无障碍增强**：结果行勾选框 `aria-label` 由固定“全选成功项”改为含输出文件名的 `result.selectAria`（如“选择结果 zebra.pdf”）；`#resultList` 加 `role="list"`、每个 `.result-row` 加 `role="listitem"`；`#resultSummary` 的 `aria-live="polite"` 经核查 v1.22 已具备，未重复改动。
4. **G 水印角度快捷预设条**：水印角度字段新增 0°/45°/-45°/90° 快捷按钮，点击写入角度并触发既有参数变更与预览刷新；当前角度对应按钮高亮（`is-active`/`aria-pressed`），手动输入匹配角度时也会同步高亮，运行中禁用。
5. **F 体检重复内容一键去重勾选（不删文件）**：复用队列体检已计算的 SHA-256 内容指纹，在重复组汇总项内新增“仅保留首个参与生成（取消其余重复勾选）”按钮；点击后仅调整勾选状态——全未选默认态建立显式选择（非重复文件与每组首个勾选、重复组其余取消），已有勾选态仅处理重复组（每组首个确保勾选、其余取消），**绝不删除/移动/重命名任何文件**，操作后刷新文件列表、全选态、命名预览与体检列表并提示取消数量，可随时手动重新勾选，完全可逆。
6. **版本标识**：4 处运行值更新为 v1.23.0（另含 CSS 注释 1 处版本标记，共 5 处）；zh/en 文案同步新增。

## 三、验证命令与真实结果摘要

- **静态检查**：`python3 /tmp/v123-build/static-check.py` → 14 个内联 `<script>` 块 `node --check` 全部通过；真实标签外部 http(s) 引用 0（select 由 10 增至 11）；v1.22 回归保护符号与 v1.23 新增符号齐全；版本号 5 处 v1.23.0、无残留 v1.22.0；`=== STATIC CHECK PASS ===`。
- **专项 E2E**：`cd /tmp/v123-build && python3 e2e-v123-results-queue-wm-a11y.py` → **23/23 passed**（V 版本/外链 1、G 角度 2、E 占位符 2、C 无障碍 3、A 排序与持久化 7、F 体检去重 6、Z 无 pageerror/外链 2），无 pageerror、无外部请求。
- **全量回归**（脚本复制自 v1.22 归档，仅在 /tmp 副本适配版本号与输出目录，未改历史归档）：
  - smoke：`SMOKE_TEST_PASSED`（含协作式取消段）；
  - edge 边界：`total=4 passed=4 failed=0`；
  - v1.16 主回归：`total=34 passed=34 failed=0`；
  - v1.19 随机密码：`total=38 passed=38 failed=0`；
  - v1.20 权限重构：`total=41 passed=41 failed=0`。
  - edge/v116/v119/v120 合计 117 项断言 + smoke 全部通过。
- 测试环境：Node v22.23.4、Python 3.12.11、Playwright + Chromium（`/usr/local/bin/chromium`，headless，`--no-sandbox`）、pypdf/pikepdf/reportlab。
- 测试驱动修复 3 处：① 补丁事务拦截伪缺口 G3（`#resultSummary` 已有 aria-live），删除冗余组后 34 组成功；② A 持久化 E2E 等待由 visible 改为 attached（reload 后工具栏隐藏，产品逻辑正确）；③ F 去重按钮漏设 `id='queueDedupeBtn'`（产品缺陷），补设后 23/23 通过。详见 `implementation-notes.md`。
- 测试夹具 `/tmp/pdf-encrypt-check/sample-text.pdf` 因 /tmp 易失被清理，已用 reportlab 重建等价样本（1,487 B）后 edge/v116 通过；属测试环境恢复，非产品缺陷。

## 四、产物路径

- 工作主文件（最新成功版本）：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 版本化 HTML：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool_v1.23.0.html`
- 版本目录：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.23.0/`（含 upgrade-plan.md、implementation-notes.md、verification-report.md、manifest.json、本 README、专项 E2E 与输出、static-check、apply-v123.py、regression/、evidence/、code-snapshot.tar.gz）
- 根目录 README 入口：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/readme-（v1.23.0）.md`

## 五、回滚方式

- 用 v1.22.0 版本化副本覆盖主文件即可回滚：`pdf-watermark-tool_v1.22.0.html`（SHA-256 `a9ec0f056e418d497817e0d2ea5e7ffe077381dcd33c82f81e5c2ba3bada11d6`）复制为 `pdf-watermark-tool.html`。
- 或使用 `upgrade-versions/versions/v1.22.0/code-snapshot.tar.gz` 恢复；v1.23.0 版本目录与快照不可变。
- 本版本为纯前端单文件改动，无数据库/服务端迁移；新增 localStorage 键 `wb-image-pdf-result-sort-v1` 为纯展示偏好，旧版本忽略该键，回滚无需额外清理。

## 六、已知问题 / 遗留限制

- **B 协作式取消确定性 pending 慢夹具 E2E 继续顺延至 v1.24**：本轮 smoke 取消段（1200ms 慢夹具 + 协作式停止，断言“已停止”、0 失败行、无 pageerror）已真实通过；独立可控 pending Promise 夹具边际价值有限且有悬挂稳定性风险，不强行新增。
- 体检重复项在文件行的 warning 文案带“解析失败：”前缀（v1.15 既有渲染：重复提示并入 `row.warning` 后统一加前缀），措辞对“内容重复提示”略有误导，非本次引入，列入后续候选 I（体检定位/文案优化）。
- 未做每文件独立水印（M）、统一纸张 A4/Letter（H）、运行历史摘要复制（M）、配置导入原子化（D）、ZIP 条目排序（Q）、移动触控增强（N）、水印字符计数（K）；详见 upgrade-plan.md 评分表。
- 既有边界延续：图片型 PDF 文字不可选；浏览器端 pdf-lib 权限密码静默忽略（UI 已说明）。
- 本地 Windows F 盘备份状态：**成功（success）**。2026-12-07 23:38 切换至本地电脑 MYREMOTEPC（PowerShell 7.6.4），目标目录 `F:\我的小程序\pdf-watermark-tool`；`pdf-watermark-tool_v1.23.0.html` 经 `Get-FileHash -Algorithm SHA256` 校验为 `FBF2128731FE988536EBF20D0A91C80F8EBE94C7F10EE27E728FD1EFFA86D245`（3,428,838 字节，与云端 sha256sum 一致）；验证报告、实施记录、manifest 备份至 `F:\我的小程序\pdf-watermark-tool\v1.23.0-reports\`；本 README 随最终版备份至 F 盘根目录并以 Get-FileHash 校验，完整文件清单与哈希见 `upgrade-versions/run-log.json` 当次 run 的 `local_backup`。本地备份为副本，回滚优先使用云端版本目录或版本化 HTML。

## 七、离线单文件与文件不上传约束确认

- 本版本保持单文件 HTML、原生 JS、CSS/JS/图标全部内联，零真实外部 `<script src>/<link href=http>`（静态检查实测 0），file:// 双击可用，默认零外部网络依赖。
- 不引入服务端、账号、付费 API 或构建步骤；文件仅在本地浏览器处理，不上传。
- 未执行 git push、生产/公开发布、删除用户数据、支付、凭据修改或对外消息发送；未在日志/报告中写入密码、Cookie、token。
