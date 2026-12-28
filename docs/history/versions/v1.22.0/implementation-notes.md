# v1.22.0 实施记录（implementation-notes）

- 版本：v1.22.0（MINOR，向后兼容功能）
- 触发：第二个 7 天周期第 1 次定时触发（cycle-local=1，全局 trigger_number=8），2026-12-06 23:06（Asia/Shanghai）启动；非手动试运行。
- 基线：v1.21.0 工作主文件 `pdf-watermark-tool.html`，SHA-256 `9c30a5aae1841a233f01d876a8020239fd60fb0caf7c152fbf8aac28182d1f49`，3,406,958 B。
- 最终：`pdf-watermark-tool.html`，SHA-256 `a9ec0f056e418d497817e0d2ea5e7ffe077381dcd33c82f81e5c2ba3bada11d6`，3,415,516 B。
- 补丁方式：断言式 Python 补丁 `/tmp/v122-build/apply-v122.py`（25 组替换，全部命中且唯一才写回；补丁前基线备份 `/tmp/v122-build/before-v122.html`）。未使用 Git，归档用 `version_store.py snapshot`。

## 1. 当次组合范围（5 个入选方案）

1. **G 水印布局模式：平铺（默认兼容）/ 居中单条**。
2. **K 水印文字占位符与多行**（`{date}/{time}/{index}/{original}/{name}` + `\n` 换行）。
3. **O 生成进行中离开页面保护**（`beforeunload`）。
4. **R 表单校验错误 ARIA 联动**（`aria-invalid` / `aria-describedby`）。
5. **S 文件队列键盘效率**（Delete 移除聚焦文件、聚焦文件列表时 Ctrl/⌘+A 全选）。

配套测试债（不占 5 方案名额）：B 协作式取消确定性慢夹具 E2E 本版本**顺延**（见第 5 节）；现有 smoke 取消段在回归中通过。

## 2. 实际改动清单（按补丁项）

### 2.1 水印表达力（G + K，同一子主题）

- `#wmText` 由单行 `<input type="text" maxlength="60">` 改为 `<textarea id="wmText" rows="2" maxlength="120">`，保留 id 与 `el.wmText` 缓存，`.value` 接口不变；初始值「仅供内部使用」放入标签体。
- 水印参数区新增 `#wmLayout` 下拉（`tile` 平铺默认 / `center` 居中单条），含 zh/en 文案 `wm.layout / wm.layoutTile / wm.layoutCenter / wm.layoutHint` 与 `aria-label`；option 带 `data-i18n`，i18n 引擎对 option 设 textContent。
- 设置链路贯通 `layout` 字段：
  - `normalizeWmSettings`：text 截断上限 60→120（保留换行）；新增 `layout = s.layout === 'center' ? 'center' : 'tile'`，返回 settings 含 `layout`（旧配置缺字段归一为 tile）。
  - `collectWmSettings`：返回 `layout: el.wmLayout ? el.wmLayout.value : 'tile'`。
  - `applyWmSettings`：回填 `el.wmLayout.value = settings.layout || 'tile'`。
  - `readOpts`：返回对象新增 `layout`（预览/生成/重试统一出口）。
  - `el` 缓存新增 `wmLayout: document.getElementById('wmLayout')`。
  - `#wmLayout` 加入 `onParamChange` 事件绑定数组（input/change），切换即 `persistWmSettings()` 并刷新预览（实施中补漏，见第 4 节）。
- 引擎 `window.Watermark.apply(canvas, opts)`（watermark.js IIFE）重写：
  - 解析 `layout`（默认 tile）；文本按 `/\r\n|\r|\n/` 拆行；新增内部 `drawBlock(x,y,size)` 以 (x,y) 为多行块中心逐行 `fillText`（行高 1.25×字号）。
  - `tile` 分支保持 v1.21 网格斜向平铺，落点改调 `drawBlock`；单行文本时块高为 0、首行 y=0，与旧版 `fillText(text,0,0)` 等价。
  - `center` 分支在页面中心绘制一条：先按 `baseSize` 测量最宽行，超过页宽 72% 时等比缩小（下限 10px），`translate(w/2,h/2)` 后旋转 angle 绘制多行块；opacity/color 合成复用原 `globalAlpha + drawImage(layer)`。
- 占位符调用层渲染（业务主脚本，新增辅助函数块，插在 `clearFiles` 前，函数声明提升）：
  - `renderWmTextTemplate(text, ctx)`：白名单替换 `{date}`(YYYY-MM-DD)、`{time}`(HH:MM)、`{index}`(0-based 序号 +1，支持 `{index:03d}` 宽度补零)、`{original}`(去扩展名主名)、`{name}`(含扩展名)；未知 `{xxx}` 原样保留；无 ctx 时仅替换 date/time。
  - `withRenderedWmText(opts, ctx)`：浅拷贝 opts 后替换 `text`，**不污染共享 opts**。
  - `stripExt(name)`、`buildItemWmContext(item,index)`（生成/重试按当前文件与批次序号）、`buildPreviewWmContext()`（预览取 `state.files[0]`，index=0）。
  - 预览 `renderPreviewPage` 的 apply 改为 `apply(raw, withRenderedWmText(opts, buildPreviewWmContext()))`；生成 `processFileItem` 循环改为 `apply(canvases[p], withRenderedWmText(opts, buildItemWmContext(item, index)))`，重试路径复用 `processFileItem` 自动覆盖。

### 2.2 健壮性（O）

- 新增 `updateBeforeUnloadGuard()`：`state.running` 为真且未挂载时设置 `window.onbeforeunload`（返回 `tr('run.leaveGuard')`，触发浏览器原生离开确认）；非运行态卸载为 `null`。
- 在 `updateRunState()` 末尾调用（running 变化统一出口）；`clearFiles` 运行中直接 return、结束后经 `updateRunState` 卸载；正常下载不触发 beforeunload。
- zh/en 新增 `run.leaveGuard` 文案。

### 2.3 无障碍（R）

- `validate()` 末尾遍历 `errEls` 的循环升级：新增 `ERR_FIELD_MAP`（err 元素 key → 输入控件 id；仅 `text→wmText` 特殊，其余同名），错误非空时 `setAttribute('aria-invalid','true')` 与 `aria-describedby=<errId>`，错误清除时移除这两个属性（describedby 仅在等于本 err id 时移除，避免误删其他描述）。
- `validateNameTemplates()` 原本独立写命名错误文本（不经过 validate 的 errEls 循环），新增嵌套 `syncNameAria(errEl, inputId, msg)` 并对 `pdfNameTemplate`/`zipNameTemplate` 同步 aria（实施中补漏，见第 4 节）。
- 加密 4 字段经 `validateSecuritySettings()` 合并进 `errors`，由 validate 循环统一覆盖。

### 2.4 键盘效率（S）

- 新增 `removeFileById(id)`：非运行态定位 `state.files` 下标、splice、清理 `state.selectedFiles[id]`、保守释放 `blob:` 对象 URL（objectUrl/url/previewUrl，try/catch），收尾复用 `moveFileById` 的 `renderFileList/renderQueueHealth/updateNamePreview/schedulePreview/updateRunState`。
- `#fileList` 新增独立 keydown 监听器（不改动原 Alt+↑/↓ 监听器）：
  - `Delete`（非运行中、目标为 `.file-item` 行）：preventDefault + `removeFileById`，焦点移到相邻行（`min(delIdx, 剩余行数-1)`）。
  - `Ctrl/⌘+A`（事件目标在 `#fileList` 内）：preventDefault + 既有 `toggleAllVisibleFiles(true)`；输入框/全局场景不拦截，避免与浏览器全选冲突。
- 快捷键帮助弹窗 `#shortcutHelpModal` 新增两条静态 `<li>`（Delete 移除聚焦文件、Ctrl/⌘+A 全选当前文件），zh/en 字典补 `help.deleteFile`、`help.selectAllFiles`。

### 2.5 版本标识

- 4 处运行值 `v1.21.0 → v1.22.0`：`#appVersion`、运行历史 version fallback、collectConfig appVersion、exportConfig version（全文件 `v1.21.0` 仅这 4 处，历史注释不改）。

## 3. 关键技术决策

- **占位符在调用层渲染、引擎保持纯粹**：`Watermark.apply` 只接收最终文本与 `layout`，不感知文件上下文；通过 `withRenderedWmText` 局部拷贝避免污染生成批次共享的 `opts`。
- **默认行为零回归**：`layout` 默认 `tile`，引擎单行平铺路径与 v1.21 数值等价；`center` 仅在用户显式选择时启用，且字号自适应防溢出。
- **离开保护不阻断下载**：beforeunload 仅在 `state.running` 挂载；文件下载走 `<a download>`/blob，不触发页面卸载。
- **Ctrl+A 作用域收敛**：仅当事件冒泡自 `#fileList` 时拦截，避免影响水印文字、命名模板等输入框内的原生全选。
- **ARIA 与现有错误渲染共存**：validate 循环负责水印/加密字段，`validateNameTemplates` 独立渲染处补同名联动，最终状态以后执行的命名校验为准，无冲突。
- **单文件离线约束保持**：全部 JS/CSS/图标内联，零真实外部 `<script src>/<link href=http>`（HTMLParser 实测 0），无服务端/账号/构建依赖，file:// 双击可用。

## 4. 实施中由测试驱动发现并修复的缺陷（真实记录）

1. **collect 正则替换转义错误**：首版补丁在 raw 字符串 replacement 中写入 `\'#808080\'`，落盘为 JS 非法 token（`node --check` 报 Invalid or unexpected token）。改为 `lambda m: ...` 函数替换，彻底规避 replacement 转义歧义；normalize 同步改 lambda。
2. **validate ARIA 正则提前闭合**：非贪婪正则在赋值语句后第一个 `}`（内层 `if` 闭合）停止，残留外层 `for` 的 `}` 导致括号失衡（`node --check` 报 `Unexpected token 'function'`）。正则结尾改为匹配两个连续闭合括号 `\}\s*\}`（if + for）。
3. **G1 布局切换不持久化**：专项 E2E 首次 13/15，`G1-persist-center-after-reload` 失败（reload 后回到 tile）。根因是新增 `#wmLayout` 未加入 `onParamChange` 绑定数组，切换不触发 collect/persist（生成时 readOpts 直读 select 值故当次生效，但不保存、不刷新预览）。补入绑定数组后 23/23。
4. **R1 命名模板 ARIA 超时**：`R1-nameTemplate-aria-invalid` 等待超时。根因是 `validateNameTemplates()` 独立写 `err-pdfNameTemplate` 文本、不经过 validate 的 errEls 循环，ARIA 未联动。在该函数内补 `syncNameAria` 后通过。

以上修复均在 `/tmp/v122-build/apply-v122.py` 中固化，从 v1.21 基线一次性干净重跑（事务性：任一锚点不符即不写回），最终静态检查与 E2E 全绿。

## 5. 偏差、顺延与遗留

- **B 协作式取消确定性 E2E 顺延**：该候选在评分中未进入前 5（用户价值间接、时序复杂，约 77 分），原计划作为配套测试债轻量实施；实施阶段优先保证 5 个产品方案、专项 E2E 与全量回归，且现有 `regression-smoke-v121.py` 取消段在 v1.22 上 `SMOKE_TEST_PASSED`，故确定性慢夹具（monkey-patch `fileToCanvases` 可控 pending + 取消断言）顺延至 v1.23，不在本版本强行塞入。
- **落选候选（评分见 upgrade-plan.md）**：E 队列体检增强（现有 inspectQueue 已含 PDF 页数/图片尺寸/总字节/重复指纹，增量有限）、P 复制结果摘要（与结果 CSV 重叠）、H 统一纸张 A4/Letter（改变图片化版式、回归风险中）、M 每文件独立水印（队列项级覆盖、单版本范围失控）、J 存储损坏容错（wm/name/history/custom 加载均已有 try/catch，剔除避免凑数）。
- 未做 Git 提交/标签（项目无 Git）；未执行任何 push、生产发布、删除用户数据、支付、凭据修改或对外发送。
- 已知限制延续：图片型 PDF 文字不可选（浏览器端 pdf-lib 权限密码静默忽略的既有边界，v1.20 已在 UI 文案说明）；`center` 布局为单条居中、不做每页多位置自定义；占位符仅支持白名单 5 个，未知占位符原样保留。

## 6. 回滚

- 补丁前基线 `/tmp/v122-build/before-v122.html`（= v1.21.0，SHA `9c30a5aa…`，易失临时目录）。
- 项目根版本化副本 `pdf-watermark-tool_v1.21.0.html` 同 SHA，可直接覆盖 `pdf-watermark-tool.html` 回滚。
- v1.22.0 归档目录 `upgrade-versions/versions/v1.22.0/` 不可变；回滚优先用 v1.21.0 版本化 HTML 或 v1.21 版本目录 `code-snapshot.tar.gz`。
