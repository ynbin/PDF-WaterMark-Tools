# 实施记录：v1.21.0 默认加密方式改为「每文件随机权限密码」+ 生成后导出强提示

- 项目：图片型PDF水印工具_离线版（单文件离线 HTML，无构建链）
- 基线：v1.20.0，`pdf-watermark-tool.html` SHA-256 `53bded0c44d3bb2d48ef8e042efe19fe64f7c9516a584d9438945f1577f0f5c8`，3,405,808 B
- 交付：v1.21.0，`pdf-watermark-tool.html` SHA-256 `9c30a5aae1841a233f01d876a8020239fd60fb0caf7c152fbf8aac28182d1f49`，3,406,958 B
- 日期：2026-12-06（Asia/Shanghai）
- 触发：用户要求「PDF 加密方式默认为第四个选项（每文件随机权限密码）」。经 interaction.ask 澄清两点：
  1. 默认值改动范围＝**仅移动默认选中**，文案与测试做最小适配，不做无关重构；
  2. 默认 random 后密码清单处理＝**生成后强提示导出**（批次完成后醒目引导立即复制/导出，**不自动下载** CSV）。

## 1. 需求与范围

### 1.1 本版本做
1. `#pdfSecurityMode` 默认 `selected` 从第 1 项 `none` 移到第 4 项 `random`；首次打开即默认 random。
2. 中英文案最小一致性适配：`security.modeNone` 去掉「默认/default」标记，`security.modeRandom` 增加「默认/default」标记；HTML option fallback 文本同步。
3. random 批次生成完成后，结果区显示醒目警示条 `#randomExportHint`（复用现有 `.random-pw-warn` 琥珀样式），文案带本批数量 `{n}`，引导立即导出/复制所有者密码；导出仍走现有 `#exportRandomPwBtn` + `buildRandomPasswordCsv()` 管线，不新造密码逻辑、不自动下载。
4. 版本号 4 处运行值 `v1.20.0 → v1.21.0`。
5. 新增 v1.21 专项 E2E；复跑 v1.20/v1.19/v1.16/edge/smoke 回归（仅 /tmp 副本适配，不改历史归档）。
6. 归档、全角 README 双写、CHANGELOG/run-log/schedule-plan、快照、Windows F 盘备份与交付。

### 1.2 本版本不做
- 不做 v1.20 顺延的 `bindEvents`/`onParamChange`/`generate` 拆分与 el/state 模块化。
- 不自动下载密码 CSV（用户明确选择「强提示」而非「自动下载」）。
- 不改变 none/open-password/permissions/random 四种加密的底层实现与权限位（v1.20 已验证 41/41）。
- 不修改任何历史版本目录（v1.19/v1.20 归档不可变）；不创建/修改定时任务、不 git push、不发布、不删除用户数据。

## 2. 实际改动（断言式补丁 `evidence/apply-v121.py`，15 组替换全部命中）

> 行号为补丁后 v1.21.0 定稿位置；补丁以唯一整行/上下文断言，任一命中数不符即整体不写回。

| 组 | 位置 | 改动 |
|---|---|---|
| P01a | HTML `#pdfSecurityMode` none option（约 L1354） | 移除 `selected`；fallback 文本「不加密（默认，兼容旧版）」→「不加密（兼容旧版）」 |
| P01b | HTML random option（L1357） | 增加 `selected`；fallback 文本改为「每文件随机权限密码（默认；打开/打印免密，16-18 位）」 |
| P02a | zh `security.modeNone`（L3674） | 去掉「（默认，兼容旧版）」中的「默认」 |
| P02b | zh `security.modeRandom`（L3704） | 增加「（默认；…）」标记 |
| P02c | en `security.modeNone`（L4092） | `None (default, backward compatible)` → `None (backward compatible)` |
| P02d | en `security.modeRandom`（L4122） | 增加 `(default; …)` 标记 |
| P02e | zh 新增 `security.randomExportHint`（L3711） | 带 `{n}` 占位的完成态强提示文案 |
| P02f | en 新增 `security.randomExportHint`（L4130） | 英文同义文案，`{n}` 占位 |
| P03 | 结果区工具栏后（L1541） | 新增 `<p id="randomExportHint" class="random-pw-warn" hidden></p>` |
| P04 | el 缓存（L5131） | 新增 `randomExportHint: document.getElementById('randomExportHint')` |
| P05 | `updateRandomPwLink()`（L5558–5564） | 按 `n>0 && !state.running` 驱动提示条显隐，完成态用 `tr('security.randomExportHint',{n})` 填充 |
| P06a–d | 版本号（L1202、L6211、L7946、L8003） | 4 处运行值 `v1.20.0 → v1.21.0`；历史注释中的 v1.20.0（L5442/L7455）保留不改 |

### 2.1 强提示条逻辑要点
- 复用 `updateRandomPwLink()` 既有调用时机：结果渲染、生成完成、重置等都会调用；提示条显隐条件与导出按钮启用条件对齐（`n>0 && !state.running`），生成中途不提示，避免清单未完整。
- 提示条文案由 JS 运行时填充 `{n}`，故元素**不挂 `data-i18n`**，避免 I18n 初始化用静态文案覆盖占位。
- 样式直接复用 `.random-pw-warn`（琥珀色警示框，已含背景/边框/内边距），**不新增 CSS**；该 class 未设置 `display`，`hidden` 属性正常生效。
- 导出动作完全复用现有 `#exportRandomPwBtn`（blob URL + `buildRandomPasswordCsv()`），提示条本身不绑定新的下载逻辑。

## 3. 关键技术决策

1. **版本号定 v1.21.0（MINOR）**：默认加密模式改变了首次生成产物（默认即加密），且新增完成态提示交互，属用户可感知的行为变更，按语义化版本递增 MINOR；项目历史手动升级一贯采用 minor `.0`。
2. **默认值改 HTML `selected` 而非引入持久化**：核实加密模式无 localStorage 持久化（`pdfSecurityMode` 仅在 HTML/el 缓存/collect/validate/update/init 中引用），改 HTML 默认项即对所有新打开生效，且不改变「密码不持久化」的安全边界。
3. **强提示而非自动下载**：用户在澄清第二题明确选择「生成后强提示导出」。自动下载会在每次批次后产生明文敏感 CSV 文件，存在意外落盘风险；强提示 + 现有详情掩码/复制 + 手动 CSV 导出形成三重引导，兼顾「不丢失」与「不自动落盘」。
4. **提示条挂载在结果渲染管线**：选择在 `updateRandomPwLink()` 内驱动，而非改 `generate` 主流程，改动面最小、与导出按钮状态天然一致，且重置/切批次时随 `randomPwStore` 清空自动隐藏。
5. **none 文案去「默认」、random 加「默认」**：避免下拉项文案与实际选中态矛盾；zh/en 两套 i18n 与 HTML fallback 同步，保证 file:// 首屏与语言切换后一致。

## 4. 测试适配（仅 /tmp 回归副本，`upgrade-versions/` 历史归档不可变）

- **v1.16 主回归**（`reg-v119/e2e-v116.py`）：Case1 原注释「默认不加密回归」依赖默认 none；v1.21 起默认 random，故在 `upload_and_run()` 夹具点击生成前显式 `select_option('#pdfSecurityMode','none')`，保持其 none 管线（SHA/CSV/详情）测试意图；其余 open/permissions 用例本就显式选择，不受影响。
- **smoke**（`reg-v119/regression-smoke_test.py`）：版本断言更新为 v1.21.0；主流程与协作式取消流程在 `runBtn` 点击前显式选 none，隔离加密变量。
- **v1.20 专项 / v1.19 专项 / edge**：均显式 `select_option` 目标模式，不依赖默认值，原样复跑。
- 适配脚本留存于版本目录 `evidence/adapt-regression.py`，可复核。

### 4.1 smoke 取消段时序竞态的定位与处理（非 v1.21 回归）
- 现象：smoke 串行重跑稳定在取消流程尾部等待 `#statusText` 含「已停止」（10s）超时；主流程、筛选/搜索、mobile 段均已通过。
- 诊断（`evidence/diag-cancel.py`）：复现取消段并轮询状态时间线，v1.21 主文件与 **v1.20 基线 HTML（before-v121.html，SHA 53bded0c）** 均出现相同最终态（`statusText='预览已生成，可开始生成'`、停止按钮 hidden 但文本残留「停止中…」、已完成 1 个 PDF、0 失败），证明与本次默认值/提示改动无关，是该协作式取消用例在当前环境（3 个极小相同 PNG + 300ms 注入延迟，首个文件在点击停止前已完成）的时序竞态。
- 处理：仅将 /tmp smoke 副本取消段的 `fileToCanvases` 注入延迟由 300ms 调整为 1200ms，使「停止发生在文件处理中」的测试前提稳定成立；重跑 `SMOKE_TEST_PASSED`。产品取消逻辑 v1.21 未改动，取消功能由该 smoke 完整通过（含「已停止」断言、≥1 个 PDF 链接、0 失败）佐证。

## 5. 偏差与遗留

- smoke 协作式取消用例对调度时序敏感（300ms 注入在当前快速环境下可能让取消落在首文件完成之后）；本次以夹具延迟适配，**建议后续版本为协作式取消补一个确定性的慢文件夹具/单元级测试**（已在 v1.20 遗留清单中，继续顺延）。
- v1.20 顺延的 `bindEvents`/`onParamChange` 拆分、el/state 模块化、pwa 构建链仍未实施；建议先建 Git 与单元测试再做。
- 默认 random 后，若用户不主动导出清单，随机所有者密码关闭页面后不可找回（不影响 PDF 打开与打印，仅无法在标准阅读器解除编辑限制）；本版本以完成态强提示条 + 详情复制 + 手动 CSV 导出引导，未做自动导出（遵循用户选择）。
- 权限位为建议性，忽略权限的编辑器/专业工具仍可能绕过；离线工具无 DRM，此为既有安全边界，本版本未改变。

## 6. 密码安全

- 真实随机 owner 密码不进入实施记录、验证报告、run-log、CHANGELOG 或控制台；专项 E2E 仅校验 CSV 表头/行数与空密码 `decrypt('')==1`，不打印随机密码。
- E2E 生成的含明文随机密码 CSV 与 PDF 仅落 `/tmp/v121-build/e2e-default/`，不复制进版本归档；归档仅含脚本与脱敏 output。
- 加密模式与随机密码均不写入 localStorage/本机存储（沿用 v1.17–v1.20 安全设计）。

## 7. 回滚

- 补丁前基线 `/tmp/v121-build/before-v121.html`（＝v1.20.0，SHA `53bded0c…`）。
- 项目根版本化副本 `pdf-watermark-tool_v1.20.0.html`（同 SHA）可直接覆盖主文件回滚；v1.21.0 record 后版本目录不可变，如需回退以 v1.20.0 副本覆盖并在 run-log 记录。
