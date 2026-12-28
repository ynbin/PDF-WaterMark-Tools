# 图片型PDF水印工具_离线版 v1.22.0 升级方案

- 基线：v1.21.0（工作主文件 `pdf-watermark-tool.html`，SHA-256 `9c30a5aae1841a233f01d876a8020239fd60fb0caf7c152fbf8aac28182d1f49`，3,406,958 B）
- 日期：2026-12-06（Asia/Shanghai）
- 触发：第二个 7 天周期第 1 次定时触发（cycle-local=1，全局 trigger_number=8）；以最新成功版本 v1.21.0 为基线，不回退、不覆盖历史版本。
- 主题：**水印表达力 + 本地健壮性 + 无障碍/键盘效率增强包**（组合 5 个入选方案，强相关项合并为同一版本主题，逐项可运行、可验证）。

## 1. 目标与范围

### 1.1 必做（In Scope，5 个入选方案）

1. **G 水印布局模式：平铺（默认，兼容旧版）/ 居中单条**（实用功能）
   - 水印参数区新增 `#wmLayout` 下拉（`tile` 平铺 / `center` 居中单条），zh/en 文案与 aria。
   - 设置链路贯通：`normalizeWmSettings`（默认 `tile`，旧配置缺字段归一为 tile）、`collectWmSettings`、`applyWmSettings`、`persistWmSettings`、`readOpts`（预览/生成/重试统一出口）。
   - 引擎 `window.Watermark.apply(canvas, opts)` 新增 `layout` 分支：`tile` 保持现有网格平铺（单行文本与 v1.21 等价）；`center` 在页面中心绘制一条、按页宽自适应字号、复用 angle/color/opacity，不修改原 canvas。
   - 预览与实际生成均生效（预览 `renderPreviewPage`/`doPreview`，生成 `processFileItem` 经 `readOpts`）。

2. **K 水印文字占位符与多行**（创意效率，与 G 同属水印表达力）
   - `#wmText` 由单行 `<input>` 改为 `<textarea rows="2">`（保留 id 与 el 缓存，`.value` 接口不变），maxlength 放宽到 120，placeholder/提示说明支持换行与占位符。
   - 调用层新增 `renderWmTextTemplate(text, ctx)`：白名单替换 `{date}`、`{time}`、`{index}`、`{original}`、`{name}`；未知 `{xxx}` 原样保留（避免误替换用户文字）。预览用 `state.files[0]` 上下文；生成/重试在 `processFileItem` 内按当前 item（文件名、序号、批次时间）渲染后传入引擎。
   - 引擎支持 `\n` 多行：tile 网格每个落点绘制多行块（行高=字号×1.25，块整体居中）；center 分支多行居中。单行时与旧行为等价。

3. **O 生成进行中离开页面保护**（健壮性/防误关）
   - 新增 `updateBeforeUnloadGuard()`：仅当 `state.running === true` 时挂载 `window.onbeforeunload`（返回本地提示文案，触发浏览器原生确认）；运行结束/失败/重置/清空后卸载（`window.onbeforeunload = null`）。
   - 在 `updateRunState()`（running 变化的统一出口）与生成收尾处调用；不影响正常下载（下载不触发 beforeunload），不阻断文件选择/预览。

4. **R 表单校验错误 ARIA 联动**（无障碍/体验）
   - `validate()` 末尾遍历 `errEls` 写错误文本处，同步为对应输入控件设置 `aria-invalid="true"` 与 `aria-describedby="<errId>"`；错误清除时移除这两个属性。
   - 覆盖水印 6 项（text/fontSize/spacing/opacity/angle/color）、命名 2 项（pdfNameTemplate/zipNameTemplate）、加密 4 项（openPw/openPwConfirm/ownerPw/ownerPwConfirm），用显式 `ERR_FIELD_MAP` 映射 err 元素 id → 输入控件 id，避免依赖命名猜测。

5. **S 文件队列键盘效率：Delete 移除聚焦文件 + 聚焦文件列表时 Ctrl/⌘+A 全选**（体验/效率）
   - 新增 `removeFileById(id)`：从 `state.files` 移除、清理 `state.selectedFiles[id]` 与可能的对象 URL，收尾复用 `moveFileById` 的渲染/体检/命名预览/预览/运行状态刷新。
   - `#fileList` keydown 新增 `Delete`（非运行中、目标为 `.file-item` 行）移除该行并把焦点移到相邻行；在文件列表聚焦时拦截 `Ctrl/⌘+A` 调用既有 `toggleAllVisibleFiles(true)`（仅在 `e.target.closest('#fileList')` 时生效，避免与全局/结果区冲突）。
   - 快捷键帮助弹窗 `#shortcutHelpModal` 增补这两条说明（zh/en）。

### 1.2 配套测试债（不占 5 方案名额，轻量实施）

- **B 协作式取消确定性 E2E**：新增 `e2e-v122-cancel-deterministic.py`，在测试会话内 monkey-patch `window.Converter.fileToCanvases` 为可控 pending（不改产品源码），精确制造「处理中点击停止」窗口，断言取消/已停止态、runBtn 恢复、0 成功结果、无未捕获 pageerror，重复稳定。若实施中确认无法在不改产品的前提下稳定验证，则按规则替换为下一可行候选并在报告记录，不强行交付。

### 1.3 不做（Out of Scope，避免扩散）

- 不做 v1.20/v1.21 多次顺延的 `bindEvents`/`onParamChange`/`generate` 拆分与 el/state 模块化（大重构，建议先建 Git 与单元测试）。
- 不改变 AES-256/权限位/随机 owner 密码的底层加密实现（v1.20 已 41/41、v1.21 专项 17/17）；本版本不新增任何密码持久化。
- 不做每文件独立水印（M，范围过大，顺延）、统一纸张 A4/Letter（H，改变版式风险）、ZIP 加密（既有安全边界）。
- 不修改 `upgrade-versions/` 下任何历史版本目录（v1.21 及以前归档不可变）；回归仅在 `/tmp/v122-build/` 副本适配。
- 不创建/修改定时任务、不 git push、不发布、不删除用户数据、不对外发送。

## 2. 候选发散与统一评分（11 项，权重合计 100）

评分维度与权重：用户价值 25、可行性 20、低回归风险 15（风险越低分越高）、低维护成本 10、可测试性 10、安全合规 10、易回滚 5、工作量收益 5。

| # | 候选 | 类型 | 用户价值25 | 可行性20 | 低风险15 | 低维护10 | 可测试10 | 安全10 | 易回滚5 | 工作量5 | 总分 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R | 表单校验错误 ARIA 联动（aria-invalid/describedby） | 无障碍/体验 | 17 | 20 | 15 | 9 | 10 | 10 | 5 | 5 | **91** | 入选 |
| G | 水印布局模式：平铺/居中单条 | 实用功能 | 22 | 18 | 13 | 8 | 9 | 10 | 5 | 4 | **89** | 入选 |
| O | 生成进行中离开页面保护（beforeunload） | 健壮性/防丢失 | 18 | 19 | 14 | 9 | 8 | 10 | 5 | 5 | **88** | 入选 |
| S | 文件队列 Delete 移除 + 聚焦时 Ctrl/⌘+A 全选 | 体验/效率 | 17 | 19 | 14 | 9 | 9 | 10 | 5 | 5 | **88** | 入选 |
| K | 水印文字占位符（{date}/{original}…）与多行 | 创意效率 | 21 | 17 | 12 | 7 | 9 | 10 | 5 | 4 | **85** | 入选 |
| E | 队列体检体积/页数预警增强 | 健壮性 | 12 | 18 | 14 | 8 | 8 | 10 | 5 | 4 | 79 | 落选：inspectQueue 已含 PDF 页数、图片尺寸、总字节、重复指纹，增量有限 |
| P | 一键复制本批结果摘要文本 | 效率 | 10 | 19 | 14 | 9 | 8 | 10 | 5 | 4 | 79 | 落选：与现有结果 CSV 字段高度重叠，独特性低 |
| B | 协作式取消确定性慢文件夹具/单元测试 | 可测试性 | 11 | 15 | 15 | 8 | 10 | 10 | 5 | 3 | 77 | 落选功能名额；作为配套测试债轻量实施（见 1.2） |
| H | 输出统一纸张 A4/Letter + 适配模式 | 实用功能 | 15 | 13 | 10 | 6 | 7 | 10 | 4 | 3 | 68 | 落选：改变图片化 PDF 原版式，回归风险中，顺延 |
| M | 每文件独立水印文字/布局 | 实用功能 | 20 | 12 | 8 | 5 | 7 | 10 | 4 | 2 | 68 | 落选：需队列项级水印覆盖，单版本范围失控，顺延 |
| J | 本地存储损坏统一容错提示 | 健壮性 | — | — | — | — | — | — | — | — | 已实现 | 剔除：wm/name/history/custom 加载路径均已有 try/catch 回退默认，避免重复凑数 |

入选组合说明：R/G/O/S/K 覆盖实用功能（G）、创意效率（K）、体验/无障碍（R/S）、健壮性（O），且全部为纯前端、单文件离线、可 file:// E2E 验证、不触碰加密底层；G 与 K 强相关，合并为「水印表达力」子主题，其余三项为本地健壮性/无障碍/键盘效率，整体构成一个连贯的「稳健体验增强包」。

## 3. 精确改动设计（实施时以唯一字符串断言补丁，禁止裸替换）

> 行号在压缩库与业务代码间有偏移，一律以 Grep/Read 取得的唯一上下文做断言式替换；补丁脚本 `evidence/apply-v122.py` 记录每组命中数，任一不符即整体不写回。

- P01 HTML 水印文字控件：`#wmText` 的 `<input ... maxlength="60" ...>` 改为 `<textarea id="wmText" rows="2" maxlength="120" ...></textarea>`（保留 name/aria/placeholder 钩子）；在水印参数网格新增 `#wmLayout` select（tile/center 两个 option，带 data-i18n 与 aria-label）。
- P02 i18n zh/en：新增 `wm.layoutLabel`、`wm.layoutTile`、`wm.layoutCenter`、`wm.layoutHint`、`wm.textPlaceholder`（更新为支持换行/占位符说明）、`help.deleteFile`、`help.selectAllFiles`；更新 `help` 快捷键列表（HTML 静态 `<li>` 与 zh/en 字典同步）。
- P03 水印设置链路：
  - `normalizeWmSettings`：settings 增加 `layout: s.layout === 'center' ? 'center' : 'tile'`；text 截断上限由 60 放宽到 120（保留换行，trim 首尾）。
  - `collectWmSettings`：增加 `layout: el.wmLayout ? el.wmLayout.value : 'tile'`。
  - `applyWmSettings`：回填 `el.wmLayout.value = settings.layout || 'tile'`。
  - `readOpts`：返回对象增加 `layout`（camelCase 与 `layout_pct` 不需要；引擎读 `opts.layout`）。
- P04 引擎 `watermark.js` `apply(canvas, opts)`：
  - 解析 `layout`（默认 tile）；文本按 `\n` 拆行；新增内部 `drawTextBlock(ctx, lines, x, y, size, angle, align)` 统一多行旋转绘制（单行时与旧 `fillText` 等价）。
  - tile 分支：保持现有 `for y/x` 网格与 translate/rotate，落点改调多行块绘制。
  - center 分支：在 layer 中心绘制；按文本块宽高与 `w*0.72` 上限自适应缩小字号（下限 10px），`translate(w/2,h/2)` 后旋转 angle 绘制多行块；opacity/color 合成复用现有 `octx.globalAlpha + drawImage(layer)`。
- P05 占位符渲染（业务层）：
  - 新增 `renderWmTextTemplate(text, ctx)`：白名单 `{date}`（YYYY-MM-DD）、`{time}`（HH:MM）、`{index}`（序号，支持 `{index:03d}`）、`{original}`（去扩展名主名）、`{name}`（含扩展名）；未知占位符原样保留；无 ctx 时仅替换 date/time。
  - `renderPreviewPage`/`doPreview`：用 `state.files[0]` 与当前预览页序号构造 ctx 渲染后再 `Watermark.apply`（或在 readOpts 后统一渲染，二选一，实施时取改动更小者）。
  - `processFileItem`：在 `for p` 调 `Watermark.apply` 前，按 `item`/`index`/`batchStamp` 渲染 `opts.text`，用 `Object.assign({}, opts, { text: rendered })` 传入，避免污染共享 opts。
- P06 离开保护：新增 `updateBeforeUnloadGuard()`（`state.running` 时 `window.onbeforeunload = function(){ return tr('run.leaveGuard'); }`，否则置 null）；在 `updateRunState()` 末尾调用；`generate` 收尾（finally）与 `clearFiles`/重置路径确保卸载。
- P07 ARIA 联动：新增 `ERR_FIELD_MAP`（err 元素 id → 输入控件 id）；`validate()` 的 `for (var key in errEls)` 循环内，按 `errors[key]` 非空设置 `aria-invalid=true` 与 `aria-describedby=errEls[key].id`，为空则移除；加密/命名错误同样经此循环（errEls 已含这些 key）。
- P08 队列键盘：
  - 新增 `removeFileById(id)`：定位 index、splice、清理 `state.selectedFiles[id]`、释放该项可能的 objectURL（若有），随后 `renderFileList()/renderQueueHealth()/updateNamePreview()/schedulePreview()/updateRunState()`（与 moveFileById 收尾一致）。
  - `#fileList` keydown 监听器增加：非 running、`e.key==='Delete'`、目标 `.file-item[data-id]` 时 preventDefault + removeFileById + 焦点移到相邻行；`e.ctrlKey||e.metaKey` 且 `e.key==='a'` 且 `e.target.closest('#fileList')` 时 preventDefault + `toggleAllVisibleFiles(true)`。
- P09 版本号 4 处运行值 `v1.21.0 → v1.22.0`（L1202 `#appVersion`、L6211、L7946、L8003 fallback）；全文件 `v1.21.0` 仅这 4 处，无注释命中。
- P10 页面内版本标识/CHANGELOG/根 README/全角 README/run-log/schedule-plan 按归档流程更新（record 后）。

## 4. 验收标准

### 4.1 新增专项 E2E `e2e-v122-watermark-guard-a11y-keys.py`（Playwright + Chromium，file://）

1. **G 布局**：首次加载 `#wmLayout.value==='tile'`；切 `center` 后预览不报错；hook `window.Watermark.apply` 捕获 opts.layout，生成（小 PNG/PDF）时为 `center`；切回 tile 生成 opts.layout==='tile'；刷新后布局选择被持久化（localStorage wm settings 含 layout）。
2. **K 占位符/多行**：`#wmText` 为 textarea；输入含 `{date}`、`{original}` 与换行的文本，hook 捕获 apply 的 text 已替换（不含 `{date}`、含当日日期/源主名）且含 `\n`；未知 `{notAReal}` 原样保留；生成 PDF 成功、页数≥1、无 pageerror。
3. **O 离开保护**：monkey-patch `Converter.fileToCanvases` 返回 pending Promise 制造 running 窗口，点击生成后 `window.onbeforeunload` 非空；释放并完成后 `window.onbeforeunload===null`；无未捕获 pageerror。
4. **R ARIA**：清空水印文字并触发校验（input 事件/生成），`#wmText` 出现 `aria-invalid="true"` 且 `aria-describedby` 指向 `err-text`；填回合法文字后 `aria-invalid` 被移除；加密/命名字段至少抽查一个（如清空 PDF 名模板）同样联动。
5. **S 键盘**：导入 2 个文件，聚焦第一行按 Delete，该行被移除、剩余 1 行；聚焦文件列表按 Ctrl+A，所有可见文件勾选（`state.selectedFiles` 或复选框 checked）；运行中 Delete 不删除（保护）。
6. 全程无 http/https 外部请求、无 pageerror；版本号 `#appVersion==='v1.22.0'`。

### 4.2 回归（/tmp 副本适配，不改 upgrade-versions 历史归档）

- v1.21 专项 17/17（默认 random 强提示；副本版本断言改 v1.22.0）。
- v1.20 专项 41/41、v1.19 专项 38/38、v1.16 主回归 34/34（副本夹具显式选 none 保持其测试意图）、edge 4/4、smoke PASS（取消段沿用 v1.21 的 1200ms 注入适配）。
- 静态：全部内联 `<script>` 块 `node --check` 通过；零外部 http(s) script/link；HTMLParser 静态检查。
- 配套 B：确定性取消 E2E 稳定通过（若实施）。

### 4.3 安全与隐私红线

- 本版本不改动加密实现、不新增密码持久化；E2E 不打印真实随机 owner 密码，含明文密码的临时产物仅落 `/tmp/v122-build/`，不归档。
- 不删除用户原始文件、不 git push、不发布、不对外发送、不支付、不改凭据。

## 5. 回滚

- 补丁前基线 `/tmp/v122-build/before-v122.html`（= v1.21.0，SHA `9c30a5aa…`）。
- 版本化交付副本 `pdf-watermark-tool_v1.21.0.html` 同 SHA，可直接覆盖主文件回滚。
- v1.22.0 record 成功后版本目录不可变；如需回退，用 v1.21.0 副本覆盖主文件并在 run-log 记录。

## 6. 归档与交付（record 后执行）

1. `version_store.py record v1.22.0`（先重读脚本参数；plan/notes/report 先写临时文件传入）；版本目录含 upgrade-plan.md、implementation-notes.md、verification-report.md、manifest.json、全角 `readme-（v1.22.0）.md`、专项 E2E 与脱敏 output、static-check、evidence/apply-v122.py、regression/、code-snapshot.tar.gz。
2. 全角 README 根目录与版本目录双写；CHANGELOG 顶部追加；根 README.md 同步版本表/SHA/字节/功能叙述。
3. run-log.json 追加第 8 条定时 run（trigger_number=8、cycle=2、cycle-local=1、version=v1.22.0、selected_schemes 五项、candidate_count=11、local_backup 记录 F 盘结果）；completed_triggers 第二周期独立计数（不覆盖第一周期 7）。
4. schedule-plan.json current/latest=v1.22.0、last_scheduled_run_at/version 更新；`scheduled_cycle_2` 记录第 1 次完成情况（不预写未来 runs）。
5. `snapshot --force` 重打代码快照（排除 upgrade-versions store）。
6. Windows F 盘备份：FileBatchUpload 产物 → backup-manifest-v122.json → 切 MYREMOTEPC 跑 backup-v122.ps1 → Get-FileHash 校验 ALL_MATCH；离线/失败如实记录，不伪造。
7. present_files 交付：版本化 HTML `pdf-watermark-tool_v1.22.0.html`、全角 `readme-（v1.22.0）.md`、验证报告、实施记录。

## 7. 风险与缓解

- 水印引擎多行/居中改造可能影响默认平铺：单行 tile 路径保持等价（块高为 0、首行 y=0），并由 v1.21/v1.20 回归与专项生成 E2E 兜底；若像素级差异风险高，center 仅在显式选择时启用，默认仍 tile。
- 占位符逐文件渲染需避免污染共享 opts：用 `Object.assign({}, opts, {text})` 局部传入，不回写 state。
- beforeunload 原生弹窗无法在 headless 稳定断言文案：E2E 只断言 `window.onbeforeunload` 挂载/卸载与返回值类型，不依赖原生 dialog。
- Ctrl+A 全局冲突：仅在 `e.target.closest('#fileList')` 时拦截，输入框内不拦截。
- 定时触发环境为云主机、无登录态依赖；项目为本地文件 + 云端归档，符合离线约束。
