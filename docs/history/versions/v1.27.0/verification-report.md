# v1.27.0 验证报告

- 版本：v1.27.0（第二周期第 6 次定时触发，cycle-local=6 / 全局 trigger_number=13）
- 触发/执行日期：2026-12-11（Asia/Shanghai）
- 被测文件：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 最终大小：3,507,811 字节；SHA-256 `d8b9d0d290c138f395cb92e65ae7e58d71b6bdb698fcd1956bbe9f2865e4951e`
- 运行环境：云主机 vm（linux），node v22.23.4，python3.12.11，Playwright + `/usr/local/bin/chromium`（headless，`--no-sandbox`）。

## 1. 静态检查（真实命令与结果）

命令：

```bash
cd /home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版
python3 upgrade-versions/versions/v1.27.0/static-check.py
```

结果：**PASS**（退出码 0）。关键输出：

- 14 个无 `src` 内联 `<script>` 块全部 `node --check` OK（含 1,087,183 字符 pdfjs 内联块与 224,128 字符应用主脚本块）。
- HTMLParser 真实标签外部 http(s) 引用：**0**（零外链，file:// 双击可用）。
- 符号检查 120 项齐全（含 v1.24–v1.26 回归保护符号与 v1.27 P/Q/N/X/J 五方案符号）。
- 版本号：`v1.27.0` 出现 14 处；残留 `v1.26.0=0`、`v1.25.0=0`、`v1.23.0=1`（历史 CSS 注释）、`v1.22.0=0`。
- i18n：`zh=550 en=550`；引用 html=244 / tr=198 / I18n.t=22，合计 452，**missing=0**；动态前缀 `preflight.` 白名单由 6 个字典键支撑。
- 结构断言：exportHistoryCsvBtn / configPreviewModal / detailCopyShaBtn / cleanDoneFilesBtn / previewExportPngBtn 均存在。

## 2. v1.27 专项 E2E（真实命令与结果）

命令：

```bash
cd upgrade-versions/versions/v1.27.0
python3 e2e-v127-pqn-xj.py | tee e2e-v127-output.txt
```

结果：**41/41 passed**（退出码 0）。分组覆盖：

- V 版本/离线：`#appVersion=v1.27.0`、零 http(s) 请求、无 pageerror（3 项）。
- P 历史：种子 3 行→3 个删除按钮；删除 h2 后持久化为 [h1,h3]；CSV 带 BOM 与 11 列表头、表头+2 数据行、已删 v1.26.0 行不出现；空历史警告（9 项）。
- Q 详情复制：成功结果详情显示输出名与 64 位 SHA-256；stub clipboard 下复制文件名与 SHA 均与详情一致（5 项）。
- N 配置预览闸门：合法配置渲染 5 段、确认按钮可用、确认前 DPI 200 不变；确认后 DPI=300；取消不改（仍 300）；非法 app/schema 确认禁用；Esc 关闭（11 项）。
- X 队列清理：2 个成功结果前置成立；清理后 `#fileList` 清空而 `#resultList .result-ok` 仍为 2，状态提示“已从队列移除”；空队列提示“没有可清理”（6 项）。
- J 预览 PNG：下载文件头为 `89 50 4E 47 0D 0A 1A 0A`（合法 PNG），文件名 `watermark-preview_*.png`；无预览时防御提示（4 项）。
- Y 双语：en 下 `Export history CSV`、`Clean finished`、`Export preview PNG` 均为英文而非 key 原文，无 pageerror（3 项）。

说明：Q 组通过 `add_init_script` 注入 `navigator.clipboard.writeText` 桩捕获复制内容，避免 headless 剪贴板权限抖动；未在日志/报告中记录任何密码。

## 3. 全量回归（v1.26 继承的 7 个脚本，/tmp 副本适配版本断言）

命令（/tmp 副本，不改历史归档）：

```bash
cp upgrade-versions/versions/v1.26.0/regression/scripts/*.py \
   upgrade-versions/versions/v1.26.0/regression/scripts/run-all.sh /tmp/v127-regression/
# 副本内仅替换 /tmp/v126-regression→/tmp/v127-regression、/tmp/v126-e2e-regression→/tmp/v127-e2e-regression、v1.26.0→v1.27.0
cd /tmp/v127-regression && bash run-all.sh
```

结果（run-all.log 与复跑日志已归档至 `regression/scripts/`）：

| 脚本 | 结果 | 证据 |
|---|---|---|
| regression-smoke-v121.py | PASS | `SMOKE_TEST_PASSED`，退出码 0 |
| e2e-v116-edge.py | PASS（复跑） | 4/4，`EDGE_EXIT=0` |
| e2e-v116.py | PASS（复跑） | 34/34，`V116_EXIT=0` |
| e2e-v119-random-owner.py | PASS | 38/38，退出码 0 |
| e2e-v120-permissions-refactor.py | PASS | 41/41，退出码 0 |
| e2e-v124.py | PASS | 32/32，退出码 0 |
| e2e-v125-nas-failure-camera-i18n.py | PASS | 31/31，退出码 0 |

**环境夹具说明（如实记录）**：首轮 `e2e-v116.py`/`e2e-v116-edge.py` 因 `/tmp/pdf-encrypt-check/sample-text.pdf` 随云主机 /tmp 重启被清空而 `FileNotFoundError(2)`（首轮分别 0/5、0/2），属测试夹具缺失，非 v1.27 产品回归。用 reportlab 重建 3 页 `sample-text.pdf`（2,566 B）后单独复跑，两脚本全部通过；产品 HTML 未因该失败改动。其余 5 个脚本首轮即通过。

## 4. 离线与安全约束复核

- 单文件 HTML、原生 JS、CSS/JS/图标内联；14 个内联脚本块语法全过；真实标签零外部 http(s) 引用，file:// 双击可用。
- 未引入服务端、账号、付费 API 或构建步骤；未把任何文件上传到外部；测试仅在本机 file:// 与本机临时 http 服务（v1.25 脚本的非 loopback 探测，不对外发送数据）进行。
- 未写入/打印密码、Cookie、token；Q 复制仅涉及本地文件名与 SHA-256。
- 未执行 git push、生产部署、强制推送、删除用户数据、支付、凭据修改或对外消息发送。

## 5. 回滚方式

1. 优先使用云端版本化副本：`pdf-watermark-tool_v1.26.0.html`（SHA-256 `640264ab…c0af23`）覆盖回 `pdf-watermark-tool.html` 即可回到 v1.26.0。
2. 或使用版本目录 `upgrade-versions/versions/v1.26.0/code-snapshot.tar.gz` 恢复 v1.26.0 工作主文件。
3. 本地 F 盘备份 `F:\我的小程序\pdf-watermark-tool\pdf-watermark-tool_v1.26.0.html` 亦可作为离线回滚副本。
4. v1.27.0 为向后兼容新增功能，未改既有数据结构与持久化键；回滚后新增的历史 CSV/详情复制/配置预览/队列清理/预览导出入口随旧版消失，不影响既有 localStorage 数据。

## 6. 遗留问题

- X 仅精确匹配 sourceName，重命名导致不一致时保守不清理（见实施记录）。
- J 导出为预览位图 PNG，非原始 PDF 页；分辨率受预览缩放限制。
- R/M 等顺延候选见 upgrade-plan.md；本地 F 盘备份状态以 run-log.json `local_backup` 为准。
