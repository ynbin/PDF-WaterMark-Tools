# 验证报告：v1.28.0（第二周期第 7 次触发，收官）

- 验证时间：2026-12-12 23:17–23:33（Asia/Shanghai）
- 被测文件：`pdf-watermark-tool.html`（最终 3,514,422 B，SHA-256 `56a3d87b5e772da104c39b754128045b3b5a8faa9e71c86959f1097fa9edc84e`）
- 基线：v1.27.0（SHA `d8b9d0d290c138f395cb92e65ae7e58d71b6bdb698fcd1956bbe9f2865e4951e`）
- 结论：**PASS**（静态检查、专项 E2E、全量回归均通过；无未修复产品缺陷）。

## 1. 静态检查（PASS）

命令：
```
python3 upgrade-versions/versions/v1.28.0/static-check.py
```
结果（真实输出见版本目录 `static-check-output.txt`）：
- 内联 `<script>` 块 **14 个**，全部 `node --check` 通过（0 语法错误）。
- 真实标签外部 http(s) 引用：**0**（`file://` 离线约束保持）。
- 关键符号检查 **143 项**全部存在（含 v1.24–v1.27 回归保护符号 + 本轮 C/B/A/D/E 新符号与新 id）。
- 版本号：`v1.28.0` 出现 15 次；`v1.27.0` 残留 0；`v1.26.0` 残留 0；`v1.23.0` 保留 1 处历史 CSS 注释（与 v1.27 门禁一致）。
- i18n：**zh=en=561**；HTML `data-i18n*` + `tr()` + `I18n.t()` 引用合计 463，**缺失 0**；动态前缀 `preflight.` 有 6 个支撑键。
- 结构断言：`wmTextCount/wmTextWarn/detailDownloadBtn/historyFilter/historySearch`、`@media (prefers-reduced-motion: reduce)`、`#results` 的 `tabindex="-1"` 均为 True。
- 最终 SHA-256：`56a3d87b5e772da104c39b754128045b3b5a8faa9e71c86959f1097fa9edc84e`。

## 2. 专项 E2E（PASS，36/36）

脚本：`upgrade-versions/versions/v1.28.0/e2e-v128-cbaed.py`（Playwright + `/usr/local/bin/chromium`，全部 `file://` 本地，产物仅落 `/tmp/v128-e2e`）。
输出：`e2e-v128-output.txt`（36/36 passed，退出码 0）。

覆盖：
- **V 版本/离线/异常**：徽标 `v1.28.0`；零 http(s) 外部请求；无 pageerror。
- **C 水印字数**：初始化计数与 textarea 长度一致（默认恢复文本 6 字 → `6/120 字`）；输入 10 字 → `10/120 字` 且无预警；输入 70 字 → 计数高亮 `is-warn`、预警可见且文案含“溢出”；清空后预警与高亮清除；英文环境 `5/120 chars`。
- **B 详情下载**：生成成功 PDF → 详情弹窗 `#detailDownloadBtn` 可见、`href` 为 `blob:`、`download=sample1.pdf`；点击触发下载，落盘文件头 `%PDF-`、大小 131,034 B；Esc 关闭弹窗；无 pageerror。
- **A 自动滚动焦点**：生成完成后 `#results` 可见且 `document.activeElement.id === 'results'`（焦点管理确定性断言）；无 pageerror。
- **D 动效降级**：`reduced_motion='reduce'` 上下文 `matchMedia(...).matches===true`；`#runBtn` 计算样式 `transitionDuration=1e-06s`（被全局规则压到 .001ms）；降级下焦点仍正确落到 `#results`；无 pageerror。
- **E 历史筛选搜索**：种子 4 条（成功/失败/成功/取消）→ 初始 4 行；success=2（h1,h3）、failed=1（h2）、cancelled=1（h4）、all=4；搜索 `v1.26.0` 命中 h2、`out` 命中 h1/h3；无匹配显示“没有符合筛选条件的历史记录”空态；清空并复位 all 恢复 4 行；无 pageerror。
- **Y 英文文案**：`All statuses`、搜索占位符含 `Search`、详情下载按钮 `Download this result`，无裸 i18n 键。

首轮曾 35/36，失败项为初始化 `updateWmTextCount is not defined`（作用域缺陷，见实施记录 §2.3）与 E 组 localStorage 时序；修复后全绿，过程与修复均留痕（evidence/apply-v128-1..4 补丁脚本、e2e-v128-output.txt）。

## 3. 全量回归（PASS）

脚本：`upgrade-versions/versions/v1.28.0/regression/scripts/run-all.sh`（/tmp 副本适配 `/tmp/v128-regression` 与 v1.28.0 版本断言，不改历史归档）。
日志：`regression/run-all.log`，7 个脚本退出码均为 0、`[FAIL]` 计数 0：

| 脚本 | 结果 |
|---|---|
| regression-smoke-v121.py | SMOKE_TEST_PASSED，EXIT=0 |
| e2e-v116-edge.py | 4/4 passed |
| e2e-v116.py | 34/34 passed |
| e2e-v119-random-owner.py | 38/38 passed |
| e2e-v120-permissions-refactor.py | 41/41 passed |
| e2e-v124.py | 32/32 passed |
| e2e-v125-nas-failure-camera-i18n.py | 31/31 passed |

合计 180 项专项断言 + 冒烟全过。说明：
- e2e-v116 依赖易失夹具 `/tmp/pdf-encrypt-check/sample-text.pdf`，启动前已用 reportlab 重建为 3 页 2,499 B 样本（夹具问题，非产品回归）。
- e2e-v125 本地 HTTP 服务器在客户端断开时打印一次 `BrokenPipeError`（socketserver 收尾噪声），该脚本 EXIT=0、31/31 通过，非产品缺陷。
- 回归覆盖 AES-256 加密、随机 owner 密码、权限位、页范围、元数据、体检、全局异常兜底、ZIP 排序、NAS 引导、批次失败汇总、移动拍照、i18n 等既有能力，确认本轮改动未造成回归。

## 4. 本地 Windows F 盘备份

云端归档完成后切换 MYREMOTEPC（env-id `client:582478:973544612720105`，PowerShell 7.6.4），将当次 HTML、全角 README 与验证/实施/manifest 下载至 `F:\我的小程序\pdf-watermark-tool`，并用 `Get-FileHash -Algorithm SHA256` 与云端 `sha256sum`/字节数比对。**最终状态、文件清单与哈希以 `upgrade-versions/run-log.json` 当次 run 的 `local_backup` 字段为准**（success/failed/skipped 均如实记录，不伪造；本地备份为副本，回滚优先使用云端版本目录、根目录版本化 HTML 或 F 盘对应版本 HTML）。

## 5. 回滚方式

1. 云端：用 `pdf-watermark-tool_v1.27.0.html`（SHA `d8b9d0d290c138f395cb92e65ae7e58d71b6bdb698fcd1956bbe9f2865e4951e`）覆盖工作主文件 `pdf-watermark-tool.html`，或从 `upgrade-versions/versions/v1.27.0/code-snapshot.tar.gz` 恢复。
2. 本地 F 盘：使用 `F:\我的小程序\pdf-watermark-tool\pdf-watermark-tool_v1.27.0.html`。
3. 本版未新增持久化键（E 筛选仅会话状态），回滚后新增入口随旧版消失，不影响既有 localStorage 数据。

## 6. 安全与约束确认

- 单文件 HTML、原生 JS、CSS/JS/图标内联，`file://` 双击可用，默认零外部网络依赖（静态检查真实标签外链 0）。
- 文件不上传；C/E 仅处理本机文本/历史摘要，B 仅下载本机已生成 blob，A/D 仅本地滚动与偏好读取；不涉及密码、Cookie、token，不发请求。
- 未执行 git push、生产部署、公开发布、支付、凭据修改或对外消息发送；未删除用户原始文件。
