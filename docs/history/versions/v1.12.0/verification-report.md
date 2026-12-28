# v1.12.0 验证报告

- 版本：v1.12.0
- 触发性质：第 4 次定时触发（计划 7 次）
- 验证时间：2026-12-02 23:06 后（Asia/Shanghai）
- 被测文件：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- HTML 大小：3,257,844 bytes
- HTML SHA-256：`72220a8dd0786266cb58a4ac7be21bfd7300647ad727a5d39518cdfca0d26328`

## 1. 静态检查

### 内联脚本语法

命令：

```bash
python3 - <<'PY'
from pathlib import Path
import re
p=Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
s=p.read_text(encoding='utf-8')
blocks=re.findall(r'<script(?:\s[^>]*)?>(.*?)</script>', s, flags=re.S|re.I)
for i,b in enumerate(blocks):
    Path(f'/tmp/v112-block-{i}.js').write_text(b, encoding='utf-8')
PY
node --check /tmp/v112-app.js
for f in /tmp/v112-block-*.js; do node --check "$f" || exit 1; done
```

结果：

- 共提取 13 个内联 script 块。
- 应用主脚本 `node --check` 通过。
- 全部 13 个内联脚本块 `node --check` 通过。
- 静态扫描外部 `http(s)://` 的 `src/href` 引用数量：0。

## 2. v1.12.0 专项浏览器冒烟

命令：

```bash
cd /home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版
python3 upgrade-versions/versions/v1.12.0/smoke_test.py
```

结果：`SMOKE_TEST_PASSED`

覆盖项：

1. 页面版本标识为 `v1.12.0`。
2. 新增控件均存在：暂停按钮、队列体检面板、结果详情弹窗、应用内 PDF 查看器。
3. 中英文切换可显示新增文案。
4. 文件队列手动下移/上移后，首行顺序按预期变化。
5. 队列体检可统计 3 个文件、2 个 PDF 页和 2 个图片文件。
6. 暂停后转换调用计数在 1200ms 内不增加，恢复后 6 个 PNG 全部生成成功。
7. 结果详情弹窗显示输出名、源文件、成功状态、耗时、输出大小、页数和“无错误”。
8. 应用内 PDF 预览器可打开 canvas、显示 `1/1`、放大到 `110%`、复位并通过 Esc 关闭。
9. 移动端 390px 视口无横向溢出，队列体检面板可见。
10. 浏览器运行期间无 pageerror，无外部 HTTP/HTTPS 请求。

真实测试输出保存在：`upgrade-versions/versions/v1.12.0/smoke-output.txt`。

### 测试过程中的失败与修复

- 首次运行在暂停后等待结果行超时：结果行在整批结束后渲染，测试时序假设错误；改为使用 `window.__delayCalls` 验证暂停期间不启动新转换。
- 第二次运行等待 `#pauseRunBtn[hidden]` 时 Playwright 默认等待可见；改为 `state="hidden"`。
- 第三次运行 PDF 缩放标签断言过早；改为等待异步渲染后的标签文本。
- 第四次运行通过。以上均为测试脚本修复，未通过跳过断言或伪造结果处理。

## 3. 既有能力回归冒烟

命令：

```bash
cd /home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版
python3 upgrade-versions/versions/v1.12.0/regression-smoke_test.py
```

结果：`SMOKE_TEST_PASSED`

回归脚本由 v1.11.0 复制并将版本断言更新为 `v1.12.0`，覆盖既有文件导入、水印、生成、ZIP、CSV、结果筛选、历史、图片查看器、移动端和协作式停止等流程。

测试过程中回归脚本首次因新增详情弹窗导致 `.modal-dialog` 严格模式命中两个节点；已将选择器限定为 `#shortcutHelpModal .modal-dialog`，重跑通过。

真实测试输出保存在：`upgrade-versions/versions/v1.12.0/regression-output.txt`。

## 4. 离线、安全与兼容性确认

- 未新增外部 CDN、服务端接口、账号、付费 API 或构建步骤。
- 未执行文件上传；浏览器测试中的外部请求断言为 0。
- 新增功能使用原生 JS、内联 CSS 和现有内联 pdf.js。
- 保留中英文切换、PDF/图片/文件夹/ZIP/水印、CSV、配置导入导出、结果筛选、运行历史、冲突策略、选中 ZIP、移动端和协作式停止能力。
- 未执行 git push、生产发布、公开发布、支付、凭据修改或对外消息发送。

## 5. 本地 Windows 备份

- 尝试时间：2026-12-02T23:26:15+08:00
- 环境：`MYREMOTEPC`（Windows PowerShell 7.6.4）
- 目标目录：`F:\我的小程序\pdf-watermark-tool`
- 状态：`success`（HTML、实施记录、测试输出、manifest 和方案已下载并通过 `Get-FileHash` 校验；版本 README 与本报告最终版在同一备份流程中同步）
- 校验方式：Windows `Get-FileHash -Algorithm SHA256` 与云端 `sha256sum` 比对。

首批已校验文件：

| 本地相对路径 | 字节数 | SHA-256 |
|---|---:|---|
| `pdf-watermark-tool_v1.12.0.html` | 3,257,844 | `72220a8dd0786266cb58a4ac7be21bfd7300647ad727a5d39518cdfca0d26328` |
| `v1.12.0-reports/implementation-notes.md` | 8,056 | `40a1fa86ad35e4bb2c03c19dcc466cb7fee39860419b9e5145ee2fa62ebc88d7` |
| `v1.12.0-reports/smoke-output.txt` | 18 | `e69fd31251079d01f18cc667c3a127cdb2dfb4d54df084943c9d6ef29abc77a0` |
| `v1.12.0-reports/regression-output.txt` | 18 | `e69fd31251079d01f18cc667c3a127cdb2dfb4d54df084943c9d6ef29abc77a0` |
| `v1.12.0-reports/manifest.json` | 1,224 | `6754b85af1bcdfad4132c84ebe85421ec8944a10d50cdf64f25bc92141f97c08` |
| `v1.12.0-reports/upgrade-plan.md` | 11,696 | `2c79cf1ab2277afc466f3e308f9dde52daf12f36b5027fac84b7e8f20bd634f0` |

本报告首次下载后又补充最终备份记录；按“哈希不一致不得覆盖”的规则，最终报告在本地另存为 `v1.12.0-reports/verification-report_retry.md`，初版 `verification-report.md` 保留为审计副本。

## 6. 结论

v1.12.0 五个入选方案均已实现并通过专项浏览器冒烟；既有能力回归冒烟通过；静态语法检查通过。当前版本可作为第 4 次定时触发的成功版本归档。
