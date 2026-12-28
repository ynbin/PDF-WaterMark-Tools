# readme-（v1.22.0）

- **版本号**：v1.22.0（MINOR，向后兼容功能）
- **触发日期**：2026-12-06（Asia/Shanghai）23:06 启动
- **触发次数**：第二个 7 天周期第 1 次定时触发（cycle-local=1，全局 trigger_number=8）；**定时任务自动执行，非手动试运行**。
- **版本主题**：水印表达力增强 + 本地健壮性 + 无障碍/键盘效率增强包（组合实施 5 个入选方案）。
- **基线**：v1.21.0（SHA-256 `9c30a5aae1841a233f01d876a8020239fd60fb0caf7c152fbf8aac28182d1f49`）。
- **最终 HTML**：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- **版本化副本**：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool_v1.22.0.html`
- **版本目录**：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.22.0/`
- **SHA-256（最终 HTML）**：`a9ec0f056e418d497817e0d2ea5e7ffe077381dcd33c82f81e5c2ba3bada11d6`（3,415,516 字节）

---

## 一、候选创意发散与评分（共 11 个候选）

评分权重：用户价值 25、可行性 20、低回归风险 15、低维护成本 10、可测试性 10、安全合规 10、易回滚 5、工作量收益 5（风险/成本/难度类按越低越好计分）。

| 候选 | 类型 | 总分 | 结论 |
|---|---|---|---|
| R 表单校验错误 ARIA 联动（aria-invalid/describedby） | 无障碍/体验 | **91** | 入选 |
| G 水印布局模式：平铺/居中单条 | 实用功能 | **89** | 入选 |
| O 生成进行中离开页面保护（beforeunload） | 健壮性/防丢失 | **88** | 入选 |
| S 文件队列 Delete 移除 + 聚焦时 Ctrl/⌘+A 全选 | 体验/效率 | **88** | 入选 |
| K 水印文字占位符（{date}/{original}…）与多行 | 创意效率 | **85** | 入选 |
| E 队列体检体积/页数预警增强 | 健壮性 | 79 | 落选：现有 inspectQueue 已含 PDF 页数、图片尺寸、总字节、重复指纹，增量有限 |
| P 一键复制本批结果摘要文本 | 效率 | 79 | 落选：与现有结果 CSV 字段高度重叠，独特性低 |
| B 协作式取消确定性慢夹具/单元测试 | 可测试性 | 77 | 落选功能名额；作为配套测试债，本版本顺延（smoke 取消段已通过） |
| H 输出统一纸张 A4/Letter + 适配模式 | 实用功能 | 68 | 落选：改变图片化 PDF 原版式，回归风险中，顺延 |
| M 每文件独立水印文字/布局 | 实用功能 | 68 | 落选：需队列项级水印覆盖，单版本范围失控，顺延 |
| J 本地存储损坏统一容错提示 | 健壮性 | 已实现 | 剔除：wm/name/history/custom 加载路径均已有 try/catch 回退默认，避免重复凑数 |

**入选理由**：R/G/O/S/K 覆盖实用功能（G）、创意效率（K）、体验/无障碍（R/S）、健壮性（O），全部为纯前端、单文件离线、可 file:// E2E 验证、不触碰加密底层；G 与 K 强相关，合并为「水印表达力」子主题，其余三项构成「稳健体验增强包」。

## 二、关键功能与改动

1. **G 水印布局模式**：水印参数区新增「水印布局」下拉（平铺 tile 默认 / 居中单条 center）。`normalize/collect/apply/readOpts` 全链路贯通 `layout`（旧配置缺省归一为 tile）；引擎 `Watermark.apply` 新增 center 分支（页面中心单条、按页宽 72% 自适应字号、复用角度/颜色/透明度），tile 默认路径与 v1.21 单行行为等价。预览与实际生成均生效，选择持久化到 localStorage。
2. **K 水印占位符与多行**：水印文字由单行输入改为多行文本框（maxlength 120）。支持 `{date}`、`{time}`、`{index}`（支持 `{index:03d}`）、`{original}`（去扩展名主名）、`{name}`（含扩展名），按每个文件在生成/重试时渲染；未知 `{xxx}` 原样保留。引擎支持 `\n` 多行居中绘制（平铺与居中均支持）。
3. **O 生成中离开保护**：`state.running` 时挂载 `window.onbeforeunload`（本地提示文案），生成结束/失败/重置后自动卸载；不阻断正常文件下载。
4. **R 表单校验 ARIA 联动**：水印 6 项、命名 2 项、加密 4 项错误出现时设置 `aria-invalid="true"` 与 `aria-describedby` 指向对应错误 `<em>`，错误清除时移除；命名模板独立校验路径也已补齐联动。
5. **S 文件队列键盘效率**：文件列表聚焦时按 `Delete` 移除当前聚焦文件（清理选中态与 blob URL，焦点移到相邻行，运行中保护）；聚焦文件列表时 `Ctrl/⌘+A` 全选可见文件（仅在文件列表内拦截，不影响输入框原生全选）；快捷键帮助弹窗同步新增两条说明（zh/en）。
6. **版本标识**：4 处运行值更新为 v1.22.0；zh/en 文案同步新增。

## 三、验证命令与真实结果摘要

- **静态检查**：`python3 /tmp/v122-build/static-check.py` → 14 个内联 `<script>` 块 `node --check` 全部通过；真实标签外部 http(s) 引用 0；关键符号齐全；版本号 4 处 v1.22.0、无残留 v1.21.0；`=== STATIC CHECK PASS ===`。
- **专项 E2E**：`cd /tmp/v122-build && python3 e2e-v122-watermark-guard-a11y-keys.py` → **V122_SUMMARY 23/23**（G 5、K 6、R 5、S 3、O 2、版本/外链/pageerror 2），无 pageerror、无外部请求。
- **全量回归**（脚本复制自 v1.21 归档，仅在 /tmp 副本适配版本号与输出目录，未改历史归档）：
  - smoke：`SMOKE_TEST_PASSED`；
  - edge 边界：`total=4 passed=4 failed=0`；
  - v1.16 主回归：`total=34 passed=34 failed=0`；
  - v1.19 随机密码：`total=38 passed=38 failed=0`；
  - v1.20 权限重构：`total=41 passed=41 failed=0`。
- 测试环境：Node v22.23.4、Python 3.12.11、Playwright + Chromium 146（`/usr/local/bin/chromium`，headless，`--no-sandbox`）、pypdf/pikepdf/reportlab。
- 过程中由测试驱动修复 4 个真实问题（collect 正则转义、ARIA 正则括号、wmLayout 事件绑定缺失、命名模板 ARIA 独立渲染），详见 `implementation-notes.md`。
- 测试夹具 `/tmp/pdf-encrypt-check/sample-text.pdf` 因 /tmp 易失被清理，已用 reportlab 重建等价样本后 edge/v116 通过；属测试环境恢复，非产品缺陷。

## 四、产物路径

- 工作主文件（最新成功版本）：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 版本化 HTML：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool_v1.22.0.html`
- 版本目录：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.22.0/`（含 upgrade-plan.md、implementation-notes.md、verification-report.md、manifest.json、本 README、专项 E2E 与输出、static-check、regression/、evidence/、code-snapshot.tar.gz）
- 根目录 README 入口：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/readme-（v1.22.0）.md`

## 五、回滚方式

- 用 v1.21.0 版本化副本覆盖主文件即可回滚：`pdf-watermark-tool_v1.21.0.html`（SHA-256 `9c30a5aae1841a233f01d876a8020239fd60fb0caf7c152fbf8aac28182d1f49`）复制为 `pdf-watermark-tool.html`。
- 或使用 `upgrade-versions/versions/v1.21.0/code-snapshot.tar.gz` 恢复；v1.22.0 版本目录与快照不可变。
- 本版本为纯前端单文件改动，无数据库/服务端迁移，回滚无需额外清理。

## 六、已知问题 / 遗留限制

- B 协作式取消确定性慢夹具 E2E 顺延至 v1.23（当前由 smoke 取消段与既有取消回归兜底）。
- 未做每文件独立水印（M）、统一纸张 A4/Letter（H）、复制结果摘要（P）；队列体检已有页数/体积/重复指纹，未做增量（E）。
- `center` 布局为页面中央单条，暂不支持每页多位置/自定义坐标；占位符仅支持白名单 5 个，未知占位符原样保留。
- 既有边界延续：图片型 PDF 文字不可选；浏览器端 pdf-lib 权限密码静默忽略（UI 已说明）。
- 本地 Windows F 盘备份状态：**成功（success）**。2026-12-06T23:46:24+08:00 切换至本地电脑 MYREMOTEPC，目标目录 `F:\我的小程序\pdf-watermark-tool`；`pdf-watermark-tool_v1.22.0.html` 经 `Get-FileHash -Algorithm SHA256` 校验为 `A9EC0F056E418D497817E0D2EA5E7FFE077381DCD33C82F81E5C2BA3BADA11D6`（3,415,516 字节，与云端 sha256sum 一致）；验证报告、实施记录、manifest 备份至 `F:\我的小程序\pdf-watermark-tool\v1.22.0-reports\`；本 README 随最终版备份至 F 盘根目录并以 Get-FileHash 校验，完整文件清单与哈希见 `upgrade-versions/run-log.json` 当次 run 的 `local_backup`。本地备份为副本，回滚优先使用云端版本目录或版本化 HTML。

## 七、离线单文件与文件不上传约束确认

- 本版本保持单文件 HTML、原生 JS、CSS/JS/图标全部内联，零真实外部 `<script src>/<link href=http>`（静态检查实测 0），file:// 双击可用，默认零外部网络依赖。
- 不引入服务端、账号、付费 API 或构建步骤；文件仅在本地浏览器处理，不上传。
- 未执行 git push、生产/公开发布、删除用户数据、支付、凭据修改或对外消息发送；未在日志/报告中写入密码、Cookie、token。
