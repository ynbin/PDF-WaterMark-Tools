# readme-（v1.12.0）

- 版本号：v1.12.0
- 触发日期：2026-12-02
- 触发性质：第 4 次定时触发（计划 7 次；v1.6.0–v1.8.0 为手动试运行，不计入 7 次定时触发）
- 版本主题：队列控制、预检透明与结果回看增强包
- 基线版本：v1.11.0
- 最终 HTML：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool_v1.12.0.html`
- 工作主文件：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 版本目录：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.12.0/`
- HTML 大小：3,257,844 bytes
- HTML SHA-256：`72220a8dd0786266cb58a4ac7be21bfd7300647ad727a5d39518cdfca0d26328`

## 1. 候选创意总数与评分

本次共发散 **11 个互不重复候选**，覆盖实用功能、体验/创意效率、健壮性/可测试性/可维护性。评分权重为：用户价值 25、可行性 20、回归风险 15、维护成本 10、可测试性 10、安全合规 10、回滚难度 5、工作量收益 5；风险、成本和难度类按越低越好计分。

| 排名 | 候选方案 | 总分 | 结论 |
|---:|---|---:|---|
| 1 | 文件队列手动上移/下移排序 | 93 | 入选 |
| 2 | 批量暂停/继续（文件边界） | 89 | 入选 |
| 3 | 处理前队列体检摘要 | 89 | 入选 |
| 4 | 结果详情弹窗 | 89 | 入选 |
| 5 | 应用内输出 PDF 预览器 | 85 | 入选 |
| 6 | 弹窗焦点陷阱与 aria-live 增强 | 84 | 顺延：快捷键弹窗已有焦点陷阱，本版本先覆盖新弹窗基础可访问性 |
| 7 | Blob URL 生命周期清理 | 80 | 顺延：结果 PDF blob 仍需保留给下载，贸然释放有破坏下载风险 |
| 8 | 水印预览多页与缩放增强 | 77 | 顺延：当前首页预览已满足主要参数确认，全量渲染回归成本较高 |
| 9 | 重复文件内容指纹检测 | 75 | 顺延：现有路径、大小和修改时间去重已覆盖常见场景 |
| 10 | PDF 页码范围选择 | 74 | 顺延：涉及转换引擎、输出页数语义和 UI 状态，单版本范围偏大 |
| 11 | 失败自动重试与退避 | 72 | 顺延：已有手动重试，自动重试可能放大重复处理风险 |

### 入选理由

1. **文件队列手动上移/下移排序（93）**：用户价值高、实现集中在队列状态和 DOM 重渲染，回归风险低，可通过浏览器冒烟直接验证顺序变化。
2. **批量暂停/继续（89）**：大批次处理时可在文件边界让出资源，且不中断当前文件，避免半截 PDF；与现有协作式停止机制可共用状态。
3. **处理前队列体检摘要（89）**：在生成前透明展示 PDF 页数、图片尺寸和总规模，有助于减少大文件等待和内存压力；全部本地解析，无安全外发。
4. **结果详情弹窗（89）**：集中回看单文件耗时、输出大小、页数和错误原因，提升结果可核对性；实现为只读弹窗，回归面小。
5. **应用内输出 PDF 预览器（85）**：下载前即可确认水印效果，复用已内联 pdf.js，不引入外部依赖；通过 blob 读取本次生成结果，关闭时清理渲染资源。

## 2. 关键功能与改动

- 文件队列每行新增上移、下移按钮；手动移动后切回默认排序并同步命名预览。
- 运行栏新增暂停/继续按钮；暂停在当前文件完成后的文件边界生效，停止操作会清除暂停状态。
- 文件区新增“体检队列”面板，本地统计文件数、总大小、PDF 页数、图片数量和办公文档数量。
- 每个结果行新增“详情”按钮，弹窗展示输出名、源文件、状态、耗时、输出大小、页面/图片数和错误说明。
- 成功结果新增“应用内预览”，支持 PDF 翻页、缩放、复位、方向键和 Esc 关闭。
- 中英文 i18n、移动端布局、深色模式和语言切换刷新同步覆盖。
- 清空文件时同步重置暂停状态、关闭结果详情和 PDF 预览器。
- 页面版本标识、根 README、CHANGELOG、INDEX 和运行日志同步更新。

## 3. 验证命令与真实结果摘要

### 静态检查

```bash
node --check /tmp/v112-app.js
for f in /tmp/v112-block-*.js; do node --check "$f" || exit 1; done
```

结果：13 个内联 script 块全部通过 `node --check`；静态扫描外部 `http(s)://` 的 `src/href` 引用为 0。

### 专项浏览器冒烟

```bash
cd /home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版
python3 upgrade-versions/versions/v1.12.0/smoke_test.py
```

结果：`SMOKE_TEST_PASSED`。覆盖手动排序、队列体检、暂停/继续、结果详情、应用内 PDF 预览、中英文、移动端、pageerror 和外部请求检查。

### 回归冒烟

```bash
cd /home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版
python3 upgrade-versions/versions/v1.12.0/regression-smoke_test.py
```

结果：`SMOKE_TEST_PASSED`。回归脚本由 v1.11.0 更新版本断言，覆盖既有生成、ZIP、筛选、历史、图片查看器、移动端和协作式停止等流程。

测试过程中曾出现 4 次测试脚本时序/选择器问题：暂停后错误等待结果行、Playwright 对 hidden 选择器默认等待可见、PDF 缩放标签异步更新、回归脚本 `.modal-dialog` 严格模式命中两个弹窗；均已修正测试脚本并重跑通过，未跳过产品断言。

## 4. 归档路径

- 版本目录：`upgrade-versions/versions/v1.12.0/`
- 方案：`upgrade-versions/versions/v1.12.0/upgrade-plan.md`
- 实施记录：`upgrade-versions/versions/v1.12.0/implementation-notes.md`
- 验证报告：`upgrade-versions/versions/v1.12.0/verification-report.md`
- 专项测试：`upgrade-versions/versions/v1.12.0/smoke_test.py`
- 回归测试：`upgrade-versions/versions/v1.12.0/regression-smoke_test.py`
- 版本清单：`upgrade-versions/versions/v1.12.0/manifest.json`
- 源码快照：`upgrade-versions/versions/v1.12.0/code-snapshot.tar.gz`

## 5. 回滚方式

1. 使用根目录 `pdf-watermark-tool_v1.11.0.html` 覆盖工作主文件 `pdf-watermark-tool.html`。
2. 或从 `upgrade-versions/versions/v1.11.0/code-snapshot.tar.gz` 恢复 v1.11.0 归档。
3. 本地 Windows 备份目录 `F:\我的小程序\pdf-watermark-tool` 中保留 v1.11.0 HTML 和 README，可直接打开。
4. v1.12.0 版本目录、版本化 HTML、README 和测试记录保留为审计记录，不删除。

## 6. 已知问题与遗留限制

- 暂停只在文件边界生效，不能立即中断当前 PDF 转换或水印烧录。
- 队列体检对 Office/表格文件只标记“按版式渲染”，不提供预解析页数。
- 应用内 PDF 预览面向本次生成的 PDF blob，不替代用户自行打开本地 PDF。
- 结果详情仅在当前页面会话中可查看；刷新后可从运行历史查看摘要，但不保留完整输出字节和错误详情。
- 本版本未实现 PDF 页码范围、内容哈希去重、自动退避重试和全量水印多页预览。

## 7. 离线单文件与文件不上传确认

- CSS、JavaScript、图标和 pdf.js 均内联在单个 HTML 中。
- 未新增外部 CDN、服务端、账号、付费 API、构建步骤或外部网络依赖。
- 文件仅在浏览器本地读取、转换和生成，不上传服务器。
- 未执行 git push、生产发布、公开发布、支付、凭据修改或对外消息发送。

## 8. 本地 Windows 备份

- 尝试时间：2026-12-02T23:26:15+08:00
- 环境：`MYREMOTEPC`（Windows PowerShell 7.6.4）
- 目标目录：`F:\我的小程序\pdf-watermark-tool`
- 状态：`success`（HTML 与首批报告已下载并通过 `Get-FileHash` 校验；本 README 作为必备文件同步到目标目录，其 SHA-256 由 `upgrade-versions/run-log.json` 记录）
- 校验方式：Windows `Get-FileHash -Algorithm SHA256` 与云端 `sha256sum` 比对。

已校验文件：

| 本地相对路径 | 字节数 | SHA-256 |
|---|---:|---|
| `pdf-watermark-tool_v1.12.0.html` | 3,257,844 | `72220a8dd0786266cb58a4ac7be21bfd7300647ad727a5d39518cdfca0d26328` |
| `v1.12.0-reports/verification-report.md` | 4,628 | `13c67f169f141618190b18bb0f811a31727ce36cf302a0081d8228893969a619`（首次下载的审计副本，已被最终版取代） |
| `v1.12.0-reports/verification-report_retry.md` | 5,803 | `1682272ba914fbce06bee6e8fa74bbc901609ca8bc8b9857acc0f29d1ce6791b`（最终验证报告） |
| `v1.12.0-reports/implementation-notes.md` | 8,056 | `40a1fa86ad35e4bb2c03c19dcc466cb7fee39860419b9e5145ee2fa62ebc88d7` |
| `v1.12.0-reports/smoke-output.txt` | 18 | `e69fd31251079d01f18cc667c3a127cdb2dfb4d54df084943c9d6ef29abc77a0` |
| `v1.12.0-reports/regression-output.txt` | 18 | `e69fd31251079d01f18cc667c3a127cdb2dfb4d54df084943c9d6ef29abc77a0` |
| `v1.12.0-reports/manifest.json` | 1,224 | `6754b85af1bcdfad4132c84ebe85421ec8944a10d50cdf64f25bc92141f97c08` |
| `v1.12.0-reports/upgrade-plan.md` | 11,696 | `2c79cf1ab2277afc466f3e308f9dde52daf12f36b5027fac84b7e8f20bd634f0` |

说明：验证报告在本地备份执行后补充最终备份记录；若同名报告已存在且哈希不同，按规则保留旧文件并将最终版另存为 `verification-report_retry.md`。
