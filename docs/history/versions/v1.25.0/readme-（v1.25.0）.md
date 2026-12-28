# PDF 水印工具（离线单文件版）v1.25.0 版本说明

- **版本号**：v1.25.0（语义化版本，MINOR 向后兼容递增）
- **触发性质**：定时任务自动触发，**非手动试运行**。第二周期第 4 次定时触发（cycle-local=4，全局 trigger_number=11），2026-12-09 23:00 窗口，实际 23:12 启动。
- **基线**：v1.24.0（SHA-256 `47b79fb944efe554c92e3fa2f0dc4184aac79049f3b1fe4e701e3259e745f15a`，3,452,077 字节），未回退、未覆盖历史版本。
- **版本主题**：NAS/受限环境适配、批量失败可诊断、移动拍照导入与 i18n 质量门禁增强包。

## 一、候选发散与最终入选（12 个候选，评分选优 5 个）

本轮共发散 **12 个**互不重复候选，覆盖安全兼容、部署体验、批量健壮、移动效率、可测试/可维护、无障碍与创意版式；按统一权重表（用户价值 25 / 可行性 20 / 低回归风险 15 / 低维护 10 / 可测试 10 / 安全合规 10 / 易回滚 5 / 工作量收益 5，风险/成本/难度类越低越好）评分。

| 排名 | 方案 | 类型 | 总分 | 结论 |
|---|---|---|---|---|
| 1 | **A 非安全上下文加密自动降级 + 前置可读提示** | 健壮/安全兼容 | 94 | 入选 |
| 2 | **Z NAS/局域网取文件前端引导（SMB/File Station）** | 体验/部署兼容 | 91 | 入选 |
| 3 | **Y zh/en i18n 键一致性与引用完整性静态检查** | 可测试/可维护 | 88 | 入选 |
| 4 | **C 批次失败原因分类汇总 + 一键复制全部失败诊断** | 健壮/批量效率 | 85 | 入选 |
| 5 | **S 手机拍照/相册快捷导入（capture）** | 移动体验/创意效率 | 84 | 入选 |
| 6 | L 本地存储可用性探测 + 早期持久化裸写加固 | 健壮/可维护 | 79 | 落选（新偏好已普遍 try/catch，早期裸写加固触碰启动回填、回归面中，顺延） |
| 7 | H 统一 :focus-visible 焦点可见性 | 无障碍/体验 | 79 | 落选（v1.22/v1.23 已密集增强，增量小，顺延） |
| 8 | J 整包配置浏览器内多套方案库 | 效率/创意 | 78 | 落选（需扩展 collect/applyConfig schema 与 CRUD UI，范围偏大，顺延） |
| 9 | T 加密密码输入显隐切换 | 安全体验 | 78 | 落选（触碰加密表单，v1.20 回归成本高，顺延） |
| 10 | M 协作式取消确定性 pending 慢夹具 E2E | 可测试性 | 73 | 落选功能名额（smoke 取消段已覆盖，继续顺延 v1.26） |
| 11 | D 统一纸张 A4/Letter 与水印坐标百分比安全区 | 实用/版式 | 69 | 落选（触碰栅格化/水印绘制核心，版式回归风险高） |
| 12 | V 多层水印叠加（主水印 + 页眉/页脚） | 创意/实用 | 68 | 落选（同触碰绘制核心，单版本范围失控） |

**入选理由**：A/Z 同属“NAS/受限部署环境适配”子主题（A 修明文 HTTP 下加密不可用导致的生成失败，Z 补浏览器沙箱下取 NAS 文件的零后端引导）；C 属“批量排障可诊断”；S 属“移动输入效率”；Y 属“质量门禁基建”。五项均为纯前端/静态检查、单文件离线、可 file:// 与非 loopback http E2E 验证，不触碰 AES-256/权限位/随机 owner 密码底层。

## 二、关键功能与改动

1. **A 非安全上下文加密自动降级（对应 NAS 问题③前端根因）**
   - 新增 `isWebCryptoSecure()` 与 `applyInsecureContextGuard()`：非安全上下文（如 `http://NAS-IP:端口`，`window.isSecureContext===false`、`crypto.subtle` 不可用）下，禁用 open-password/permissions/random 三个依赖 WebCrypto 的选项，自动切到“不加密”，隐藏密码/权限字段，并显示可读提示条 `#insecureContextHint`（说明已自动降级、如需 AES 请用 HTTPS/localhost、文件本地不上传）。
   - 安全上下文（file://、localhost、https）不干预，random 默认行为与 v1.24 完全一致；加密模式不持久化，守卫不写回偏好。
   - `processFileItem` 加密分支增加运行时兜底：非安全上下文若仍进入加密则抛友好错误进入失败分支，绝不“加密失败冒充成功”。
2. **Z NAS/局域网取文件引导（对应 NAS 问题②方案 B，零后端）**
   - 文件区新增原生 `<details class="nas-help-details">`：说明浏览器沙箱限制（非工具故障），给出 SMB 映射（`\\NAS-IP\共享文件夹`，示例 `\\192.168.1.3\Public`）与 File Station 下载两种方式；明确本离线单文件版不含服务端目录接口，纯静态、无 JS、零网络请求。
3. **Y i18n 质量门禁**
   - `static-check.py` 新增 zh/en 键集合一致性（本轮各 472 键完全一致）与 HTML `data-i18n*`、`tr('…')`、`I18n.t('…')` 字面量引用完整性检查（384 引用零缺失）；动态拼接前缀 `preflight.` 列入白名单并校验其字典支撑（6 个键）。
4. **C 批次失败汇总与一键复制**
   - 结果区新增 `#failureSummary`：批次结束且存在失败项时，按归一化错误信息分组（错误 ×N + 涉及源文件名）；“复制全部失败诊断”聚合版本/时间/序号/源文件/输出名/错误，复用脱敏原则（不含密码、文件内容、Cookie/token）；运行中隐藏，避免半成品；成功批次自动隐藏。
5. **S 手机拍照/相册导入**
   - 新增 `#chooseCameraBtn`（桌面隐藏，`@media (max-width:820px),(pointer:coarse)` 显示）与隐藏 `#cameraInput`（`accept="image/*" capture="environment"`）；点击调起相机/相册，change 复用既有 `addFiles` 流程。
6. **版本号与文案**：主文件 v1.24.0 共 9 处更新为 v1.25.0（残留 v1.23.0 仅 1 处 CSS 历史注释）；zh/en 同步新增 14 个键。

## 三、验证命令与真实结果摘要

- **静态检查**：`python3 upgrade-versions/versions/v1.25.0/static-check.py` → `=== STATIC CHECK PASS ===`。14 个内联 script 块 `node --check` 全过；真实标签零外部 http(s) 引用；42 个关键符号齐全；v1.25.0=11、残留 v1.24.0=0；i18n zh=en=472、384 引用 missing=0。
- **专项 E2E**：`python3 upgrade-versions/versions/v1.25.0/e2e-v125-nas-failure-camera-i18n.py` → **31/31 passed**。覆盖 V 版本/离线 3、A1 file:// 安全上下文不误伤 3、A2 非 loopback HTTP 自动降级并生成成功 6、Z NAS 引导 5、C 失败汇总/复制/成功隐藏 5、S 桌面隐藏/移动可见/capture/filechooser 导入 4、Y 中英双语 5。
- **全量回归**（/tmp 适配副本，未改历史归档）：smoke `SMOKE_TEST_PASSED`；edge `4/4`；v1.16 `34/34`；v1.19 `38/38`；v1.20 `41/41`；v1.24 专项复刻 `32/32`。加密底层在 A 方案改动后无回归。
- 测试输出无密码明文；A2 仅用本地 http 测试服务器托管同一离线文件，不访问外网。

## 四、产物路径与校验

- 最终 HTML（项目根，交付入口）：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool_v1.25.0.html`
- 工作主文件（最新成功版，与版本化副本同 SHA）：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 版本归档目录：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.25.0/`（含 upgrade-plan.md、implementation-notes.md、verification-report.md、manifest.json、本 README、static-check.py 与输出、专项 E2E 脚本与输出、evidence/apply-v125.py、regression/ 输出与适配脚本、code-snapshot.tar.gz）。
- **SHA-256**：`7583c137a0dfc2def72896268980a983855e8f04e380424928ad19e7ba9f18bb`（3,464,748 字节，工作主文件与版本化副本一致）。

## 五、回滚方式

1. 用 v1.24.0 版本化 HTML 覆盖工作主文件即可回到上一成功版：
   `cp pdf-watermark-tool_v1.24.0.html pdf-watermark-tool.html`（v1.24.0 SHA-256 `47b79fb944efe554c92e3fa2f0dc4184aac79049f3b1fe4e701e3259e745f15a`）。
2. 或从 `upgrade-versions/versions/v1.24.0/` 目录 / `code-snapshot.tar.gz` 恢复；本版新增偏好均为纯本地 localStorage 键，旧版本忽略，无数据库/服务端迁移。
3. 本版不涉及服务端、账号、付费 API、构建步骤或外部网络依赖，回滚后 file:// 双击即可运行。

## 六、已知问题与遗留限制

- NAS 人工排查支线与本定时主线解耦：问题②根治方案 A（扩展 pdfwm-httpd 只读 NAS 目录 API + 前端 NAS 选择器，需改 C 源码/重编译 x86_64/改 HTML/重打包/安全评审/部署授权）、问题③在真实 `http://192.168.1.3:8766` 的线上复验，均仍待用户授权与反馈；本版 A/Z 仅为可在离线 HTML 内安全完成的前端修复与引导，本轮未登录 NAS、未重打包。
- M 协作式取消确定性 pending 慢夹具 E2E 继续顺延 v1.26（本轮 smoke 取消段已稳定覆盖）。
- L/J/H/T/D/V 等落选候选见 `upgrade-plan.md` 评分表与顺延理由。
- 输出 PDF 为全新栅格化文档，不继承/清理源 PDF 元数据（沿用 v1.24 行为）。
- 本地 Windows F 盘备份状态以 `upgrade-versions/run-log.json` 当次 `local_backup` 字段为准（云端归档完成后执行并做 SHA-256/字节数校验）。

## 七、离线单文件与文件不上传约束确认

- 本版保持**单文件 HTML、原生 JS、CSS/JS/图标全部内联、file:// 双击可用、默认零外部网络依赖**；未引入服务端、账号、付费 API 或构建步骤。
- 所有文件处理在用户本机浏览器内完成，**文件不上传**；A 降级提示、Z 引导、C 诊断均不发起网络请求、不内置 NAS 凭据。
- 未执行 git push、生产/公开发布、删除用户原始文件、支付、凭据修改或对外发送；日志/报告/README 不含密码、Cookie、token。

## 八、本地 Windows 备份

- 目标目录：`F:\我的小程序\pdf-watermark-tool`（扁平存放 `pdf-watermark-tool_v1.25.0.html` 与 `readme-（v1.25.0）.md`，报告入 `v1.25.0-reports\` 子目录）。
- 备份执行与哈希校验结果：**success**（2026-12-09 云端归档完成后切换 MYREMOTEPC，PowerShell 7.6.4，`Invoke-WebRequest` 下载、`Get-FileHash -Algorithm SHA256` 逐文件比对，5/5 一致，状态 downloaded_verified）。
- 目标目录 `F:\我的小程序\pdf-watermark-tool`：扁平存放 `pdf-watermark-tool_v1.25.0.html`（3,464,748 B，SHA-256 `7583c137a0dfc2def72896268980a983855e8f04e380424928ad19e7ba9f18bb`）与 `readme-（v1.25.0）.md`（10,462 B，SHA-256 `68756109cbf11497c7d83128c3f093504226d94e87beb609a136f0a58160078e`）；报告入 `v1.25.0-reports\`（verification-report.md 9,207 B、implementation-notes.md 11,367 B、manifest.json 1,181 B，SHA-256 均与云端一致）。
- 本地备份为副本，不替代云端 `upgrade-versions/versions/v1.25.0/` 归档与 `code-snapshot.tar.gz`；回滚优先使用云端版本目录、根目录版本化 HTML 或 F 盘对应版本 HTML。机器可读权威记录见 `upgrade-versions/run-log.json` 当次 run 的 `local_backup` 字段。
