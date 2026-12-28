# 实施记录：v1.25.0

- 版本：v1.25.0（第二周期第 4 次定时触发，cycle-local=4，全局 trigger_number=11）
- 触发日期：2026-12-09（Asia/Shanghai）23:00 窗口，实际 23:12 启动。
- 基线：v1.24.0（`pdf-watermark-tool.html` SHA-256 `47b79fb944efe554c92e3fa2f0dc4184aac79049f3b1fe4e701e3259e745f15a`，3,452,077 字节；与 `pdf-watermark-tool_v1.24.0.html` 同 SHA，完整未损坏）。
- 最终产物：`pdf-watermark-tool.html` / `pdf-watermark-tool_v1.25.0.html`，SHA-256 `7583c137a0dfc2def72896268980a983855e8f04e380424928ad19e7ba9f18bb`，3,464,748 字节。
- 主题：NAS/受限环境适配、批量失败可诊断、移动拍照导入与 i18n 质量门禁增强包（入选 A/Z/Y/C/S 五方案，评分见 `upgrade-plan.md`）。

## 一、候选发散与取舍

本轮共发散 12 个互不重复候选（覆盖安全兼容、部署体验、批量健壮、移动效率、可测试/可维护、无障碍、创意版式），按统一权重表（用户价值 25 / 可行性 20 / 低回归风险 15 / 低维护 10 / 可测试 10 / 安全合规 10 / 易回滚 5 / 工作量收益 5）评分。入选总分前五：A 94、Z 91、Y 88、C 85、S 84。落选 L 79、H 79、J 78、T 78、M 73、D 69、V 68，理由与顺延建议见 `upgrade-plan.md` 第 2 节。五方案强相关项合并为同一版本主题，逐项可运行、可验证，未拆成多个版本。

## 二、补丁实施（事务脚本，可复现）

- 补丁脚本：`evidence/apply-v125.py`（归档于版本目录）。先备份干净基线 `/tmp/v125-build/before-v125.html`（SHA 与 v1.24.0 一致）。
- 机制：每组补丁 `(name, old, new, expected_count)` 先断言 `text.count(old)==expected`，全部命中后才统一写回；任一不符立即 `sys.exit(1)` 且不写文件，保证可从干净备份重跑。
- 实际执行：G01 版本号 + G02–G18 共 18 组全部 `[ok]`，orig SHA `47b79fb9…` → new SHA `7583c137…`，字节 3,452,077 → 3,464,748。

| 组 | 内容 |
|---|---|
| G01 | 主文件 `v1.24.0` 共 9 处全部替换为 `v1.25.0`（断言 count=9）；`v1.23.0` 仅保留 L1185 CSS 历史注释 1 处，`v1.22.0` 残留 0。 |
| G02 | 追加 v1.25 CSS：`.nas-help-details`、`#chooseCameraBtn` 桌面隐藏/移动显示媒体查询、`.failure-summary/.failure-group*` 分组样式（复用 `--sheet/--rule/--ink/--seal` 变量与警示色，深色模式适配）。 |
| G03 | `.choose-row` 内新增 `#chooseCameraBtn`（`data-i18n="btn.chooseCamera"` + `data-i18n-aria="camera.aria"`）。 |
| G04 | `#folderInput` 后新增隐藏 `#cameraInput`（`accept="image/*" capture="environment"`）。 |
| G05 | `#dropzone` 内粘贴提示后新增原生 `<details class="nas-help-details">`：summary + intro/SMB/File Station/note，全部 `data-i18n`，纯静态无 JS。 |
| G06 | 加密方式 `</select>` 后新增 `#insecureContextHint`（复用 `.random-pw-warn`，`hidden` + `data-i18n="security.insecureContextHint"`）。 |
| G07 | 结果区 `#randomExportHint` 后新增 `#failureSummary`（标题 + `#failureSummaryList` + `#copyAllFailuresBtn`），默认 hidden。 |
| G08 | `el` 缓存新增 `insecureContextHint`。 |
| G09 | `el` 缓存新增 `failureSummary/failureSummaryList/copyAllFailuresBtn`。 |
| G10 | `el` 缓存新增 `chooseCameraBtn/cameraInput`。 |
| G11 | 新增 `isWebCryptoSecure()` 与 `applyInsecureContextGuard()`（安全上下文幂等恢复；非安全上下文禁用 open-password/permissions/random、强制 none、`updateSecurityFields()` 隐藏密码字段、显示提示）。 |
| G12 | 启动序列 `initSecurityFields();` 后插入 `applyInsecureContextGuard();`。 |
| G13 | `processFileItem` 加密分支 `if (security.mode !== 'none')` 内、`applyPdfEncryption` 前增加 `if (!isWebCryptoSecure()) throw new Error(tr('security.insecureContextBlocked'));` 运行时兜底。 |
| G14 | 新增 `getFailedResults()/failureGroupKey()/renderFailureSummary()/buildAllFailuresDiagnostic()/copyAllFailures()`。 |
| G15 | `renderResults()` 末尾 `el.results.hidden=false` 前调用 `renderFailureSummary()`。 |
| G16 | `bindEvents` 内绑定拍照按钮点击→`cameraInput.click()`、cameraInput change→复用 `addFiles` 并复位 value、复制全部按钮→`copyAllFailures`。 |
| G17 | zh 字典新增 14 个键（A 2、Z 5、S 2、C 5）。 |
| G18 | en 字典同步新增同名 14 个键，zh/en 键集合一致。 |

## 三、关键技术决策

1. **A 守卫不持久化偏好、不误伤安全上下文**：ripgrep 核实 `pdfSecurityMode` 全文件无任何 `.value=` 回填，加密模式每次启动由 HTML `selected=random` 决定，因此守卫只在启动时做运行时强制，不写 localStorage。安全上下文（file://、localhost、https）走 `isWebCryptoSecure()` 真分支：仅恢复 option 可用、隐藏提示并 return，不修改 select 值、不调用 `updateSecurityFields()`，与 v1.24 启动路径等价；file:// 专项 A1 断言 random 默认选中、未禁用、提示隐藏。
2. **A 双保险**：正常路径由 UI 禁用加密选项 + 强制 none + 可读提示保证可生成；异常/脚本篡改路径由 `processFileItem` 加密分支的 `isWebCryptoSecure()` throw 兜底，错误进入既有失败分支（`.result-fail`），绝不“加密失败冒充成功”。安全上下文 AES-256/权限位/随机 owner 底层未改动，v1.16/v1.19/v1.20 回归兜底。
3. **A 提示条 i18n**：`<p>` 同时带 `data-i18n`（语言切换自动刷新）与守卫内显式 `textContent=tr(...)`（启动首帧双保险）；提示明确“已自动切不加密、如需 AES 用 HTTPS/localhost、文件本地不上传”，不夸大能力。
4. **Z 零后端引导**：原生 `<details>` 折叠、无 JS、零网络请求；文案以 `\\NAS-IP\共享文件夹` 占位为主、`\\192.168.1.3\Public` 仅作“例如”，不把环境特定 IP 写成逻辑；明确本离线单文件版不含服务端目录接口，与本轮定时 HTML 版本解耦。
5. **C 分组与脱敏**：按 `retranslateError(item.error)` 归一化友好消息（截断 120 字符）分组，避免脆弱的关键词分类器；`renderFailureSummary()` 仅在 `!state.running` 且存在失败项时显示，运行中增量渲染时隐藏，避免半成品；`buildAllFailuresDiagnostic()` 复用 `buildErrorDiagnostic` 的脱敏原则（版本/时间/序号/源文件/输出名/错误），不读取 `randomPwStore`、不含文件内容/密码/Cookie/token；复制走既有 `copyTextToClipboard`（非安全上下文自动 execCommand 兜底，NAS http 也可复制）。
6. **S 移动入口**：桌面 `display:none`，`@media (max-width:820px),(pointer:coarse)` 显示，兼顾窄屏与触屏笔记本；`capture="environment"` 在移动浏览器调起后置摄像头/相册，桌面 Chromium 仍可由 Playwright filechooser 拦截验证；change 处理与 `#fileInput` 完全一致复用 `addFiles`，不新增解析路径。
7. **Y i18n 门禁**：静态检查用括号配对状态机截取 `var DICT` 的 zh/en 块，逐行取首个键（避免值内 `http://` 的 `http:` 被误判为键），断言 zh/en 键集合完全一致，并校验 HTML `data-i18n*`、JS `tr('…')`、`I18n.t('…')` 字面量引用均存在于 `DICT.zh`；变量/拼接键不参与静态引用完整性，单独统计。

## 四、真实偏差、修复与测试过程（未伪造通过）

1. **Y 首跑 `missing=['preflight.']`（测试脚本缺陷，非产品缺陷）**：静态检查初版正则把 `tr('preflight.' + reason)` 中的字面量前缀 `preflight.` 当作完整键。Grep 核实 `pdf-watermark-tool.html` L7153/L7159 为 `var key = 'preflight.' + (issue.reason || 'unsupported')` 与 `tr('preflight.' + (issue.reason || 'unsupported'), …)`，运行时键 `preflight.unsupported/ignored/empty/duplicate` 在 zh（L3635–3638）/en（L4123–4126）均存在，另有静态键 `preflight.clear/count`，共 6 个字典键支撑。修正为：以 `.` 结尾的字面量视为动态前缀排除出 missing，显式 `DYNAMIC_PREFIXES={"preflight."}` 白名单审计，并新增“前缀必须有字典键支撑”校验；重跑 `=== STATIC CHECK PASS ===`（zh=en=472，384 引用 missing=0）。产品代码未因该问题改动。
2. **A2 HTTP 托管 BrokenPipeError（无害服务端日志）**：非 loopback http 专项用 `python3 -m http.server`（ThreadingTCPServer 绑定 0.0.0.0，端口动态空闲）托管项目根，浏览器预连接/探测后断连导致服务端打印 `BrokenPipeError`，但 `GET /pdf-watermark-tool.html` 已返回 200，页面 `isSecureContext=false`、守卫与生成断言全部通过；属开发服务器连接日志，非产品问题。
3. **加密测试夹具跨天被清理**：`/tmp/pdf-encrypt-check/sample-text.pdf` 不存在，用 reportlab 重建等价单页样本（仅测试环境恢复，非产品改动），edge/v116 随即通过。
4. **专项 E2E 一次通过**：v1.25 专项 31/31（V3/A1 3/A2 6/Z5/C5/S4/Y5），未出现需要回改产品代码的失败；A2 采用动态探测非 loopback IP（本轮实测 `9.138.14.244`，历史 `9.138.147.54` 已随云主机重分配变化），不硬编码 IP。
5. **回归适配（仅 /tmp 副本，未改历史归档）**：复制 v1.23.0/regression 的 5 个脚本到 `/tmp/v125-regression/`，仅把 smoke 版本断言 `v1.23.0→v1.25.0`、OUT 由 `/tmp/v123-build/regression-out` 隔离到 `/tmp/v125-regression/out`；v1.16/v1.19/v1.20 脚本无版本断言、HTML 绝对路径指向主文件，直接运行。另复制 v1.24 专项到 `/tmp/v125-regression/e2e-v124.py`，全局把脚本内 `v1.24.0` 断言改 `v1.25.0`、OUT 隔离后运行。

## 五、验证结论（详见 verification-report.md）

- 静态检查 PASS：14 个内联 script 块 `node --check` 全过；真实标签零外部 http(s) 引用；42 个关键符号齐全；版本号 v1.25.0=11、残留 v1.24.0=0、v1.23.0 仅 1 处 CSS 历史注释；i18n zh/en 各 472 键一致、384 引用零缺失。
- v1.25 专项 E2E 31/31；回归 smoke `SMOKE_TEST_PASSED`、edge 4/4、v1.16 34/34、v1.19 38/38、v1.20 41/41、v1.24 专项 32/32。

## 六、遗留与边界

- NAS 人工排查支线与本定时主线解耦：问题②根治方案 A（扩展 pdfwm-httpd 只读 NAS 目录 API + 前端 NAS 选择器，需改 C 源码/重编译/重打包/安全评审/部署授权）、问题③在真实 `http://192.168.1.3:8766` 的线上复验，均仍待用户授权/反馈；本轮 A/Z 仅为可在离线 HTML 内安全完成的前端修复与引导，未登录 NAS、未重打包。
- M 协作式取消确定性 pending 慢夹具 E2E 继续顺延 v1.26（本轮 smoke 取消段 1200ms 慢夹具已覆盖）。
- L 存储可用性探测/裸写加固、J 整包配置方案库、H 焦点环、T 密码显隐、D 纸张安全区、V 多层水印经评分落选，理由见 upgrade-plan.md。
- 本地 Windows F 盘备份在云端归档完成后执行，结果以 `run-log.json` 当次 `local_backup` 字段为准；本记录不预设其成功。
- 未执行 git push、生产/公开发布、删除用户数据、支付、凭据修改或对外发送；日志/报告/README 不含密码、Cookie、token。
