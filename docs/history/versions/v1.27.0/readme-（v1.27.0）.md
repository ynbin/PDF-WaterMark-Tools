# readme-（v1.27.0）

- **版本号**：v1.27.0（语义化版本，MINOR 向后兼容新增功能）
- **触发日期**：2026-12-11（Asia/Shanghai，周五）23:04 定时触发
- **触发序号**：第二周期第 6 次定时触发（cycle_local=6，全局 trigger_number=13）。本次为**定时自动升级**，非手动试运行。
- **执行环境**：云主机 vm（linux）；浏览器验证使用 Playwright + `/usr/local/bin/chromium` headless。
- **版本主题**：历史治理、详情复制、配置导入闸门、队列清理与预览导出的效率/健壮性增强包。

---

## 一、候选创意总数与评分

本轮在实施前发散 **12 个互不重复候选**，覆盖实用功能、体验/创意效率、健壮性/可测试性/可维护性三类，按统一权重打分（用户价值 25、可行性 20、低回归风险 15、低维护成本 10、可测试性 10、安全合规 10、易回滚 5、工作量收益 5；风险/成本/难度类越低越好）。

### 最终入选的 5 个方案（总分最高且在单文件离线约束下可安全完成）

| 编号 | 方案 | 总分 | 入选/评分理由 |
|---|---|---|---|
| **P** | 运行历史单条删除 + 历史 CSV 导出 | **90** | 历史仅有 JSON 整体导入导出，缺单条治理与表格分析；纯本地、可测、易回滚，用户价值高 |
| **Q** | 结果详情一键复制 SHA-256 / 输出文件名 | **88** | 详情已有 SHA/文件名但需手动框选，复制是高频收尾；复用既有剪贴板封装，回归风险低 |
| **N** | 配置导入预览确认 + 字段级校验 | **87** | 原导入直接 applyConfig，误导入无闸门；预览+分段校验显著降低误操作，纯前端可测 |
| **X** | 队列批量清理已成功源文件 | **82** | 批量成功后队列残留影响视觉与状态；只清队列条目、不删磁盘文件与结果，安全边界清晰 |
| **J** | 水印预览当前页导出 PNG | **82** | 预览 canvas 已存在，`toDataURL` 即可导出，创意效率高；headless 可下载并校验 PNG 魔数 |

落选/顺延：**R**（预览整组截图导出，与 J 同分但 headless 可测性弱、范围更大，顺延）；**M**（协作式取消慢夹具，v1.26 起顺延）；L/A/D/T/F 等因价值、风险或与既有能力重叠落选。完整 12 候选评分表与取舍见同目录 `upgrade-plan.md`。

---

## 二、关键功能与改动

1. **P 历史单条删除 + CSV 导出**：历史面板每行新增「删除」按钮（事件委托、`data-id` 定位、`confirm` 二次确认，仅删本机摘要并持久化重渲染）；新增「导出历史CSV」，导出带 UTF-8 BOM 的 `run-history_<时间戳>.csv`（时间/版本/触发/成功/总数/失败/跳过/取消/输出字节/耗时毫秒/ZIP 共 11 列，经 `csvEscape` 转义），空历史友好提示；不影响既有 JSON 导出/导入。
2. **Q 详情一键复制**：结果详情输出文件名与 SHA-256 改为「文本 + 复制按钮」，`copyDetailField(kind)` 复用 `copyTextToClipboard`，空值提示、成功/失败状态反馈；复制内容取自当前详情，不涉及密码。
3. **N 配置导入预览闸门**：选择配置后先弹预览弹窗，`buildConfigPreview()` 按 schema、语言、DPI、水印、命名、自定义预设分段渲染有效/将忽略/无效/缺失状态徽标；合法配置「确认导入」可用，**确认前当前设置不变**，确认后才 `applyConfig`；取消/关闭/遮罩/Esc 均不修改；非法 app/schema 禁用确认。
4. **X 队列批量清理已成功源文件**：文件工具栏新增「清理已完成」，以成功结果 `sourceName` 精确匹配队列条目，经 `confirm` 后仅移除队列条目、释放 blob URL、清理选中态并刷新相关 UI；**不删除磁盘源文件、不删除已生成结果**；无匹配友好提示，运行中点击直接返回。
5. **J 预览导出 PNG**：预览控件新增「导出预览PNG」，取 `#previewStage canvas` 经 `toDataURL('image/png')` 下载 `watermark-preview_<时间戳>.png`；无画布时防御性提示。
6. **版本与国际化**：主文件 v1.26.0 共 13 处更新为 v1.27.0（另含 1 处 v1.27 CSS 分区注释，共 14 处；残留 v1.26.0=0）；zh/en 各新增 33 个键（517→550），静态门禁键集合一致、引用零缺失。

---

## 三、验证命令与真实结果摘要

- **静态检查**：`python3 upgrade-versions/versions/v1.27.0/static-check.py` → **PASS**。14 个内联脚本块 `node --check` 全过；真实标签零外部 http(s) 引用；120 个符号齐全；i18n `zh=en=550`、452 处引用零缺失；版本断言通过。
- **专项 E2E**：`python3 upgrade-versions/versions/v1.27.0/e2e-v127-pqn-xj.py` → **41/41 passed**（V 离线 3、P 9、Q 5、N 11、X 6、J 4、Y 3），日志 `e2e-v127-output.txt`。
- **全量回归**（v1.26 继承 7 脚本，/tmp 副本适配版本断言）：smoke `SMOKE_TEST_PASSED`；v1.16-edge **4/4**、v1.16 **34/34**、v1.19 **38/38**、v1.20 **41/41**、v1.24 **32/32**、v1.25 **31/31**，日志见 `regression/scripts/`。
  - 如实记录：首轮 v1.16 两脚本因 `/tmp/pdf-encrypt-check/sample-text.pdf` 随环境重启被清空而 `FileNotFoundError`（测试夹具问题，非产品回归）；用 reportlab 重建夹具后复跑全过，产品 HTML 未因回归失败改动。
- 验证过程未伪造通过；失败与修复均记录在 `implementation-notes.md` 与 `verification-report.md`。

---

## 四、产物路径与校验

- 工作主文件（最新成功版）：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 版本化 HTML：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool_v1.27.0.html`
- 版本目录：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.27.0/`（含 upgrade-plan.md、implementation-notes.md、verification-report.md、manifest.json、static-check.py、e2e 脚本与输出、evidence/、regression/、code-snapshot.tar.gz、本 README）
- HTML 大小：3,507,811 字节；SHA-256：`d8b9d0d290c138f395cb92e65ae7e58d71b6bdb698fcd1956bbe9f2865e4951e`（工作主文件与版本化副本一致）。
- 本 README 同时保存于项目根目录 `readme-（v1.27.0）.md` 与版本目录，内容一致。

---

## 五、回滚方式

1. 用 `pdf-watermark-tool_v1.26.0.html`（SHA-256 `640264ab538a68fbd1abafc0f71ad734d1d787e7a313b0cd991a93bc19c0af23`）覆盖回 `pdf-watermark-tool.html`。
2. 或从 `upgrade-versions/versions/v1.26.0/code-snapshot.tar.gz` 恢复 v1.26.0 工作主文件。
3. 本地 F 盘备份 `F:\我的小程序\pdf-watermark-tool\pdf-watermark-tool_v1.26.0.html` 亦可离线回滚。
4. v1.27.0 为向后兼容新增功能，未改既有持久化键与数据结构；回滚后新增入口消失，不影响既有 localStorage 数据。

---

## 六、已知问题 / 遗留限制

- X 仅按 `sourceName` 精确匹配；若历史结果 sourceName 与当前队列文件名因重命名策略不一致而无法匹配，该条目不会被清理（保守不误删），可手动清空。
- J 导出的是当前预览 canvas 的 PNG（含水印叠加的预览位图），非原始 PDF 页面；高清程度受预览缩放与 canvas 分辨率限制。
- R（预览整组截图）、M（协作式取消慢夹具）等候选顺延至后续版本，详见 `upgrade-plan.md`。
- 运行历史仅存当前浏览器本地，不跨设备同步；清除站点数据会删除。
- 本地 Windows F 盘备份状态以 `upgrade-versions/run-log.json` 当次 `local_backup` 字段为准（成功/失败/跳过均如实记录，不伪造）。

---

## 七、离线单文件与文件不上传约束确认

- 本版本保持**单文件 HTML、原生 JS、CSS/JS/图标全部内联**，`file://` 双击即可运行，默认零外部网络依赖（静态检查真实标签外部引用为 0）。
- 未引入服务端、账号、付费 API 或构建步骤；转换与预览全程在本机浏览器完成，**文件不上传**。
- 未执行 git push、生产部署、强制推送、删除用户数据、支付、凭据修改或对外消息发送；未修改 NAS。
