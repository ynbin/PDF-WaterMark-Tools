# 图片型 PDF 水印工具（离线单文件）版本说明 —— v1.28.0

> 文件名严格使用全角括号：`readme-（v1.28.0）.md`。本文件同时保存于项目根目录与 `upgrade-versions/versions/v1.28.0/`。

## 一、版本基本信息

- **版本号**：v1.28.0（语义化版本，自 v1.27.0 递增 patch）
- **触发日期**：2026-12-12（Asia/Shanghai，周六）23:00 窗口，实际 23:07 启动
- **触发次序**：第二个 7 天周期第 **7** 次定时触发（cycle_local=7，全局 trigger_number=14），**第二周期收官版本**；非手动试运行。
- **版本主题**：结果收尾定位、详情下载、水印输入预警、历史检索与无障碍动效增强包。
- **基线**：v1.27.0（`pdf-watermark-tool.html` 与 `pdf-watermark-tool_v1.27.0.html` 均 3,507,811 B，SHA-256 `d8b9d0d290c138f395cb92e65ae7e58d71b6bdb698fcd1956bbe9f2865e4951e`）。未回退 v1.5、未覆盖历史版本。
- **最终产物**：
  - 工作主文件：`pdf-watermark-tool.html`（3,514,422 B）
  - 版本化副本：`pdf-watermark-tool_v1.28.0.html`（与主文件同 SHA-256）
  - SHA-256：`56a3d87b5e772da104c39b754128045b3b5a8faa9e71c86959f1097fa9edc84e`
- **版本目录**：`upgrade-versions/versions/v1.28.0/`（方案、实施记录、验证报告、manifest、本 README、static-check、专项 E2E、evidence 补丁、regression、code-snapshot.tar.gz）。

## 二、候选创意总数与最终入选 5 个方案

本轮共发散 **12 个互不重复候选**，覆盖实用功能、体验/创意效率、健壮性/可测试性/可维护性、无障碍等类型；按统一权重评分（用户价值 25、可行性 20、回归风险 15、维护成本 10、可测试性 10、安全合规 10、回滚难度 5、工作量收益 5；风险/成本/难度越低越好）。总分最高且在单文件离线约束下可安全完成的 5 个方案在**同一版本**组合实施：

| 方案 | 类型 | 评分 | 入选理由 |
|---|---|---|---|
| **C 水印文字实时字数 + 超长视觉预警** | 实用/健壮 | **89** | 输入即时反馈；纯本地长度计算，不触碰水印绘制核心与持久化；可确定性 E2E 验证 |
| **B 结果详情弹窗内“下载此结果”** | 结果浏览效率 | **88** | 复用既有 blob 原生下载，补齐详情核对 SHA/大小后的收尾路径，改动局限于弹窗 |
| **A 生成完成自动滚动结果区 + 焦点管理** | 体验/无障碍 | **84** | 长批次完成后减少手动滚动；与 D 强相关，合并为同一主题但逐项可验证 |
| **D prefers-reduced-motion 动效降级** | 无障碍/健壮 | **84** | 全局 CSS 媒体查询 + JS 偏好复用，风险极低，可运行时验证 |
| **E 运行历史状态筛选 + 关键词搜索** | 数据管理效率 | **82** | 历史记录增多后的检索效率；仅会话内内存过滤，不影响 JSON/CSV 导入导出 |

落选候选（评分与原因详见 `upgrade-plan.md` §2）：G 配置 JSON 一键复制(80)、H 结果 CSV 加水印审计列(75)、F 存储写入失败可见告警(74)、K 取消确定性 E2E 测试债(72)、I 首次使用引导(72)、N 预览适应窗口(72)、J 序号起始/补零可配置(71)。

## 三、关键功能与改动

1. **C 水印字数与超长预警**：`#wmText` 下方新增 `#wmTextCount`（`aria-live`）与 `#wmTextWarn`；新增 `WM_TEXT_SOFT_LIMIT=60` 与 `updateWmTextCount()`，输入即显示 `n/120 字`，超过 60 字计数高亮并提示斜向平铺可能溢出；接入输入、设置恢复与初始化。仅本地文本长度计算。
2. **B 详情弹窗下载**：结果详情弹窗底部新增 `#detailDownloadBtn`（`<a download>`）；成功项（含 blobUrl）显示并写入 `href=blob:...` 与安全文件名，失败/跳过项隐藏；复用原生下载，不新增 click 处理器。
3. **A 完成自动定位与焦点**：`#results` 增加 `tabindex="-1"` 与无障碍标签；新增 `scrollResultsIntoView()`，主生成流程 `renderResults()` 后平滑滚动到结果区（reduced-motion 时即时），并在焦点位于 body/运行按钮时把焦点移到结果区，避免抢占正在输入的焦点。
4. **D 动效降级**：新增 `@media (prefers-reduced-motion: reduce)` 全局块（动画/过渡时长压至 .001ms、`scroll-behavior:auto`），JS 滚动行为同步读取系统偏好。
5. **E 历史筛选与搜索**：历史面板新增状态下拉（全部/成功/失败/取消）与关键词搜索框；新增 `historyStatusOf/getFilteredHistory`，`renderRunHistory` 改用过滤结果并提供“无匹配”空态；筛选为会话状态，不写入 localStorage，不影响 CSV 全量导出与单条删除。

文案：zh/en 对称新增 11 个 i18n 键，静态检查 zh=en=561、引用零缺失。

## 四、验证命令与真实结果摘要

- **静态检查（PASS）**：`python3 upgrade-versions/versions/v1.28.0/static-check.py`
  - 14 个内联脚本块全部 `node --check` 通过；真实标签外部 http(s) 引用 0；关键符号 143 项齐全；zh=en=561、463 个 i18n 引用零缺失；v1.28.0 出现 15 次、v1.27.0 残留 0。
- **专项 E2E（PASS，36/36）**：`python3 upgrade-versions/versions/v1.28.0/e2e-v128-cbaed.py`
  - 覆盖 V（版本/离线/无 pageerror）、C（字数/预警/中英文）、B（blob 下载为合法 PDF）、A（焦点落到 `#results`）、D（reduced-motion 过渡时长 1e-06s）、E（成功/失败/取消筛选、版本/ZIP 搜索、空态、复位）、Y（英文文案）。
- **全量回归（PASS）**：`bash upgrade-versions/versions/v1.28.0/regression/scripts/run-all.sh`
  - smoke `SMOKE_TEST_PASSED`；e2e-v116-edge 4/4、e2e-v116 34/34、e2e-v119 38/38、e2e-v120 41/41、e2e-v124 32/32、e2e-v125 31/31，合计 180 项断言 + 冒烟全过，`[FAIL]` 计数 0。
- 过程中修复两处真实问题（C 函数作用域、版本号全局替换）与两处 E2E 脚本时序/断言问题，详见 `implementation-notes.md` §2.3；未伪造测试通过。

## 五、保存路径与回滚方式

- 云端工作主文件：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 云端版本化 HTML：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool_v1.28.0.html`
- 版本目录：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.28.0/`
- 全角 README：项目根 `readme-（v1.28.0）.md` 与版本目录 `readme-（v1.28.0）.md`（双写）。
- **回滚**：
  1. 用 `pdf-watermark-tool_v1.27.0.html`（SHA `d8b9d0d290c138f395cb92e65ae7e58d71b6bdb698fcd1956bbe9f2865e4951e`）覆盖工作主文件，或从 `upgrade-versions/versions/v1.27.0/code-snapshot.tar.gz` 恢复；
  2. 本地 F 盘可使用 `F:\我的小程序\pdf-watermark-tool\pdf-watermark-tool_v1.27.0.html`；
  3. 本版未新增持久化键（E 筛选仅会话状态），回滚后新增入口消失，不影响既有 localStorage 数据。

## 六、已知问题 / 遗留限制

- e2e-v125 本地 HTTP 服务器在客户端断开时打印一次 `BrokenPipeError` 收尾堆栈，脚本 EXIT=0、31/31 通过，非产品缺陷。
- E 筛选为当前面板会话状态，刷新后回到“全部”；刻意不做筛选条件持久化以避免新增存储键。
- A 的自动滚动在 headless 下以焦点断言作为确定性验证，真实浏览器行为为 `scrollIntoView`；未强依赖滚动像素位置。
- 第二周期 7 次触发到本版本收官，定时 RRULE COUNT=7 已用尽；不自动启动 v1.29.0，如需续期须另行创建/更新定时任务。
- 本地 Windows F 盘备份状态以 `upgrade-versions/run-log.json` 当次 `local_backup` 字段为准（成功/失败/跳过均如实记录，不伪造）。

## 七、离线单文件与文件不上传约束确认

- 本版本保持**单文件 HTML、原生 JS、CSS/JS/图标全部内联**，`file://` 双击即可运行，默认零外部网络依赖（静态检查真实标签外部引用为 0）。
- 文件不上传；C/E 仅处理本机文本与历史摘要，B 仅下载本机已生成 blob，A/D 仅本地滚动与偏好读取；不涉及密码、Cookie、token，不发请求。
- 未执行 git push、生产部署、公开发布、支付、凭据修改或对外消息发送；未删除用户原始文件。
