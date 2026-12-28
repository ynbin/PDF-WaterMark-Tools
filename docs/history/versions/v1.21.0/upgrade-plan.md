# 图片型PDF水印工具_离线版 v1.21.0 升级方案

- 基线：v1.20.0（工作主文件 `pdf-watermark-tool.html`，SHA-256 `53bded0c44d3bb2d48ef8e042efe19fe64f7c9516a584d9438945f1577f0f5c8`，3,405,808B）
- 日期：2026-12-06（Asia/Shanghai）
- 触发：用户要求「PDF 加密方式默认为第四个选项（每文件随机权限密码 random）」；澄清后选定：①默认值仅做最小移动 + 必要文案/测试适配；②random 批次生成完成后「强提示导出」（不自动下载 CSV）。

## 1. 目标与范围

### 1.1 必做（In Scope）
1. `#pdfSecurityMode` 默认 `selected` 从 `none`（第 1 项）移到 `random`（第 4 项）。首次打开即默认 random；加密模式无 localStorage 持久化，改 HTML 默认值对所有新打开生效。
2. 文案最小一致性适配（zh/en 各 2 条 i18n + HTML option fallback）：
   - `security.modeNone` 去掉「默认 / default」标记（不再是默认）。
   - `security.modeRandom` 增加「默认 / default」标记。
3. random 批次**生成完成后**在结果区显示醒目警示条 `#randomExportHint`（复用现有 `.random-pw-warn` 琥珀样式），文案带本批数量 `{n}`，引导立即复制/导出所有者密码；提示条内不新造导出逻辑，导出仍走现有 `#exportRandomPwBtn` + `buildRandomPasswordCsv()` 管线。**不自动下载**。
4. 版本号 4 处运行值 `v1.20.0 → v1.21.0`（L1202 `#appVersion`、L6200、L7935、L7992 fallback）；历史注释 L5442/L7455 中的 v1.20.0 保留不改。
5. 新增 v1.21 专项 E2E；复跑全部既有回归（副本适配，不改历史归档）。
6. 归档 record、全角 README 双写、CHANGELOG、run-log（第 9 条 manual_run）、schedule-plan、snapshot、Windows F 盘备份、present_files 四件。

### 1.2 不做（Out of Scope，避免扩散）
- 不做 v1.20 曾顺延的 `onParamChange`/`generate` 拆分重构。
- 不自动下载密码 CSV（用户在 Q2 明确选「生成后强提示导出」，非自动下载）。
- 不改变 random/open/permissions/none 四种加密的底层实现与权限位（v1.20 已验证 41/41）。
- 不修改任何历史版本目录（v1.19/v1.20 归档不可变）。
- 不创建/修改定时任务、不 git push、不发布、不删除用户数据。

## 2. 候选方案与取舍

| 方案 | 内容 | 优点 | 缺点 | 结论 |
|---|---|---|---|---|
| A 最小默认值 + 轻量强提示 | selected 移动 + 文案 + 复用现有导出管线的完成提示条 | 改动集中、可断言、风险低；满足 Q1「最小」与 Q2「强提示」 | 提示条为新增 DOM/逻辑，需专项测试 | **选定** |
| B 仅移动 selected | 只改 HTML selected，不做提示与文案 | 改动最小 | none 文案仍写「默认」误导；默认 random 后无导出引导，owner 易不可找回，与 Q2 冲突 | 否决 |
| C 默认 random + 自动下载 CSV | 批次完成自动触发清单下载 | 密码最不易丢 | 自动产生明文敏感文件下载，用户 Q2 明确未选；浏览器下载弹窗/多文件体验差 | 否决 |

技术取舍（AI 自主）：
- 提示条显隐复用 `updateRandomPwLink()` 的调用时机（结果渲染/完成/重置均会调用），条件与导出按钮启用条件对齐：`n>0 && !state.running`（生成中途不提示，避免清单未完整）。
- 提示条文案用 `tr('security.randomExportHint',{n})` 运行时填充，故元素不加 `data-i18n`，避免 I18n 初始化覆盖占位。
- 样式直接复用 `.random-pw-warn`（L1181，已含背景/边框/内边距），不新增 CSS；`hidden` 属性在该 class 下仍生效（class 未设 display）。

## 3. 精确改动清单（断言式补丁 apply-v121.py，命中数必须符合预期）

> 行号为 v1.20 定稿后参考，实施时以 Grep/Read 精确字符串为准；补丁用唯一上下文断言，禁止裸替换。

- P01 HTML option 默认选中与 fallback 文案（L1354 none、L1357 random）：
  - none：移除 `selected`；内联文本 `不加密（默认，兼容旧版）` → `不加密（兼容旧版）`。
  - random：增加 `selected`；内联文本 → `每文件随机权限密码（默认；打开/打印免密，16-18 位）`。
- P02 i18n zh（L3674 modeNone、L3704 modeRandom）与 en（L4092、L4122）四条文案同步；新增 zh/en `security.randomExportHint`（带 `{n}` 占位）。
- P03 结果区 DOM：在导出按钮工具栏 `</div>`（L1540）之后、`.dl-hint`（L1541）之前插入
  `<p id="randomExportHint" class="random-pw-warn" hidden></p>`。
- P04 el 缓存（L5127 `exportRandomPwBtn` 后）新增 `randomExportHint: document.getElementById('randomExportHint')`。
- P05 `updateRandomPwLink()`（L5549-5568）：在 `el.exportRandomPwBtn.hidden = n === 0;` 后加入 hint 显隐与 `tr('security.randomExportHint',{n})` 填充；`n===0` 或 `state.running` 时隐藏。
- P06 版本号 4 处运行值 `v1.20.0` → `v1.21.0`（L1202、L6200、L7935、L7992），每处带唯一上下文；注释行不动。

## 4. 验收标准

### 4.1 新增专项 e2e-v121-default-random-hint.py（Playwright + Chromium，file://）
1. 首次加载（无加密模式持久化）：`#pdfSecurityMode.value === 'random'`；`#randomPwField` 可见（hidden=false）；`option[value=none]` 未选中、`option[value=random]` 选中。
2. 不手动切换模式，导入 reportlab 样例 PDF 并生成：等待结果下载链接；生成过程中**不自动下载 CSV**（监听 download 事件，runBtn 点击到结果链接出现之间无 CSV 下载）。
3. 完成后 `#randomExportHint` 可见，文本含「导出」引导与本批数量；`#exportRandomPwBtn` 可见且启用（完成态 running=false）。
4. 点击 `#exportRandomPwBtn` 触发 CSV 下载，表头含随机密码列（复用 v1.19 夹具断言），证明导出管线未被破坏。
5. 切到 none：`#randomPwField`（加密输入区）隐藏；random 结果仍在时 hint 可保留（清单仍可导出），不断言其隐藏。
6. 页面无 pageerror、无外链请求。

### 4.2 回归（/tmp 副本适配，不改 upgrade-versions 历史归档）
- v1.20 专项 41/41（副本仅放宽/更新版本号断言到 v1.21.0，加密权限逻辑不变）。
- v1.19 专项 38/38。
- v1.16 主回归 34/34：Case1「默认不加密」在 v1.21 副本中显式 `select_option('#pdfSecurityMode','none')` 以保持其 none 管线测试意图（默认语义已由 v1.21 专项覆盖）。
- edge 4/4（显式 open-password，应不受影响）。
- smoke PASS：副本在 runBtn 前显式选 none 隔离加密变量，版本断言改 v1.21.0。
- 静态：14 个内联 script 块 `node --check` 全过；零外链（http/https 引用仅允许注释/命名空间，沿用 v1.20 检查口径）。

### 4.3 密码安全红线
- 真实随机 owner 密码不进日志/run-log/版本报告/控制台；E2E 仅用固定假密码夹具（random 模式由工具自动生成，测试只校验 CSV 结构与可解密性，不打印真实值）；含明文密码的临时产物不归档。

## 5. 回滚
- 补丁前基线 `/tmp/v121-build/before-v121.html`（= v1.20.0，SHA 53bded0c）。
- 版本化交付副本 `pdf-watermark-tool_v1.20.0.html` 同 SHA，可直接回滚主文件。
- record 成功后 v1.21.0 版本目录不可变；如需回退，用 v1.20.0 副本覆盖主文件并在 run-log 记录。

## 6. 归档与交付（record 后执行）
1. `version_store.py record v1.21.0`（先重读 SKILL.md 与脚本确认参数）；版本目录含 upgrade-plan、implementation-notes、verification-report、manifest、全角 README、专项脚本与脱敏 output、static-check、evidence/apply-v121.py、regression/、code-snapshot.tar.gz。
2. 全角 `readme-（v1.21.0）.md` 根目录与版本目录双写；CHANGELOG 顶部追加；根 README.md 同步版本表/SHA/字节/历史叙述。
3. run-log.json 追加第 9 条 manual_run（manual_runs=9；runs=7、completed_triggers=7、planned_runs=7 不变；local_backup 记录 F 盘 15+ 文件 sha256）。
4. schedule-plan.json current/latest=v1.21.0、last_manual_run_at/version 更新、新增 `manual_default_random_hint_upgrade` 对象；triggers 保持 7。
5. `snapshot --force` 重打代码快照。
6. Windows F 盘备份：FileBatchUpload 产物 → backup-manifest-v121.json → 切 MYREMOTEPC 跑 backup-v121.ps1 → 校验 ALL_MATCH。
7. present_files 四件：版本化 HTML `pdf-watermark-tool_v1.21.0.html`、全角 README、验证报告、实施记录。

## 7. 风险与缓解
- 默认 random 使首次生成的 PDF 默认加密：由专项 1/2 与 README 显著说明；none 仍可手动切回，兼容旧流程。
- owner 密码不导出不可找回：完成态强提示条 + 现有详情掩码/复制 + 手动 CSV 导出三重引导；不自动下载以避免敏感文件意外落盘。
- 旧回归依赖默认 none：仅在 /tmp 副本显式选 none 适配，历史归档与脚本不改。
- i18n 占位：hint 由 JS 填 `{n}`，元素不加 data-i18n，避免被静态翻译覆盖。
