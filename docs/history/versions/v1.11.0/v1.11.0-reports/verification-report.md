# v1.11.0 验证报告

- 版本：v1.11.0
- 触发：第 3 次定时触发（计划 7 次）
- 验证时间：2026-12-01 23:07 后（Asia/Shanghai）
- 验证环境：云主机 Linux、Chromium `/usr/local/bin/chromium`、Playwright Python
- 被测文件：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 最终大小：3,228,774 bytes
- 最终 SHA-256：`166370e507dcaf5089fc4960ba343c119df38ce2a369117225641fcf32695254`

## 1. 静态检查

### 命令

```bash
python3 - <<'PY'
from pathlib import Path
import re, subprocess
html_path = Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html')
html = html_path.read_text(encoding='utf-8')
blocks = re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', html, flags=re.I|re.S)
for i, code in enumerate(blocks, 1):
    p = Path('/tmp') / f'v111-final-block-{i:02d}.js'
    p.write_text(code, encoding='utf-8')
    r = subprocess.run(['node', '--check', str(p)], text=True, capture_output=True)
    if r.returncode:
        print(r.stderr)
        raise SystemExit(1)
print(f'NODE_CHECK_PASSED blocks={len(blocks)} bytes={html_path.stat().st_size}')
PY
sha256sum "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
wc -c "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html"
```

### 真实结果

```text
NODE_CHECK_PASSED blocks=13 bytes=3228774
166370e507dcaf5089fc4960ba343c119df38ce2a369117225641fcf32695254  pdf-watermark-tool.html
3228774 pdf-watermark-tool.html
```

关键 DOM ID 检查通过：`outputConflict`、`resetAllSettingsBtn`、`selectAllResults`、`zipSelectedBtn`、`historyBtn`、`historyPanel`、`historyList`、`clearHistoryBtn`、`imgPrevBtn`、`imgNextBtn`、`imgZoomOutBtn`、`imgZoomInBtn`、`imgZoomResetBtn`、`imgPageLabel`、`imgZoomLabel` 均存在。

## 2. v1.11.0 专项浏览器冒烟

### 命令

```bash
python3 "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.11.0/smoke_test.py" \
  2>&1 | tee "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.11.0/smoke-output.txt"
```

### 覆盖项

1. 页面版本标识为 `v1.11.0`，五个新功能控件均存在。
2. 中英文切换后新增按钮文案正确。
3. `skip` 冲突策略：两个不同 PNG 使用同一固定输出名时，1 个成功、1 个显示“已跳过重复输出名”，成功下载链接为 1 个。
4. 本地运行历史：生成后可打开面板，记录包含 `v1.11.0` 和“生成”。
5. 选中结果 ZIP：勾选成功结果后生成真实 `blob:` 下载链接，下载 ZIP 可被 `zipfile` 打开，条目为 `same.pdf`。
6. `overwrite` 冲突策略：两个结果均成功，主 ZIP 同名条目去重后仅含 `same.pdf`。
7. 全选复选框可勾选全部可见成功结果，选中 ZIP 链接可用。
8. 冲突策略与运行历史在刷新后保留。
9. 一键恢复全部设置：确认对话框后刷新，冲突策略恢复 `rename`，命名设置和运行历史 localStorage 键被清除。
10. 图片查看器：两页 PDF 可翻页、缩放、复位、键盘右方向键翻页和 Esc 关闭。
11. 390px 移动端视口无横向溢出，冲突策略控件可见。
12. 监听 `http://` / `https://` 请求，断言无外部网络请求；收集 `pageerror`，无未处理页面脚本错误。

### 首次失败与修复

首次运行在刷新后的 `page.click("#historyBtn")` 超时：

```text
playwright._impl._errors.TimeoutError: Page.click: Timeout 30000ms exceeded.
locator resolved to <button id="historyBtn" ...>运行历史</button>
element is not visible
```

根因：历史按钮最初位于 `#results` 结果工具栏内；页面刷新后没有结果，`#results` 保持 `hidden`，因此按钮不可见。修复：将“运行历史”按钮移动到输出设置配置行作为常驻入口，并同步清理移动端旧选择器。修复后重新运行通过。

### 最终结果

```text
SMOKE_TEST_PASSED
```

完整输出见 `smoke-output.txt`。

## 3. v1.10.0 既有能力回归

### 命令

```bash
python3 "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.11.0/regression-smoke_test.py" \
  2>&1 | tee "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.11.0/regression-output.txt"
```

该脚本由 v1.10.0 优化版冒烟脚本复制而来，仅将版本断言更新为 `v1.11.0`，继续覆盖：

- 内联全局对象与 JSZip 已移除检查；
- 中英文切换和快捷键帮助；
- 导入预检、重复文件、空文件、系统文件和不支持格式；
- PNG 批量生成、失败负向用例、结果筛选与关键词搜索；
- 筛选偏好刷新持久化；
- 390px 移动端布局；
- 协作式批量停止；
- `pageerror` 检查。

### 结果

```text
SMOKE_TEST_PASSED
```

完整输出见 `regression-output.txt`。

## 4. 未执行项与原因

- 未执行 `git push`、生产发布、公开发布、支付、凭据修改或对外消息发送；本任务仅要求本地版本归档与文件交付。
- 未在真实 Windows/macOS/Android 设备上手工点击；已通过 Chromium 桌面与移动视口冒烟覆盖核心交互。
- 本地 Windows F 盘备份在云端归档完成后单独执行，并以 SHA-256/字节数校验；结果写入 `run-log.json` 和版本 README。

## 5. 结论

v1.11.0 五个入选方案均已实现并通过专项浏览器冒烟；既有核心流程通过回归冒烟；静态语法检查通过；离线单文件和文件不上传约束保持。测试中发现的历史入口可见性问题已修复并复测通过，未发现遗留阻塞问题。
