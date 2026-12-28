# v1.9.0 验证报告

- 版本：v1.9.0
- 验证时间：2026-11-29 23:19（Asia/Shanghai）
- 运行环境：云主机 Linux，Python 3.12.11，Node v22.23.4，Chromium `/usr/local/bin/chromium` 146.0.7680.31，Python Playwright
- 被测文件：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/图片型PDF水印工具_离线版.html`
- 被测文件 SHA-256：`e8b45b0218d99ea8da2ed95e4d651aefcb15a4301c3b3f1265e10b6dc83167c7`
- 文件大小：3,828,773 字节

## 1. 静态检查

### 命令

```bash
python3 - <<'PY'
from pathlib import Path
from html.parser import HTMLParser
import re, subprocess, tempfile, os, hashlib
p=Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/图片型PDF水印工具_离线版.html')
s=p.read_text(encoding='utf-8')
print('size', len(s.encode('utf-8')), 'sha256', hashlib.sha256(s.encode('utf-8')).hexdigest())
class P(HTMLParser):
    def __init__(self):
        super().__init__(); self.scripts=[]; self.cur=None; self.ext=[]
    def handle_starttag(self, tag, attrs):
        d=dict(attrs)
        if tag=='script':
            if d.get('src'): self.ext.append(d['src'])
            else: self.cur=[]
        if tag in ('link','img','a') and d.get('href'):
            href=d['href']
            if href.startswith(('http://','https://')): self.ext.append(href)
    def handle_data(self, data):
        if self.cur is not None: self.cur.append(data)
    def handle_endtag(self, tag):
        if tag=='script' and self.cur is not None:
            self.scripts.append(''.join(self.cur)); self.cur=None
parser=P(); parser.feed(s)
print('inline_scripts', len(parser.scripts), 'external_http_refs', parser.ext[:10], 'count', len(parser.ext))
app=parser.scripts[-1]
out=Path('/tmp/wb_v19_app.js'); out.write_text(app, encoding='utf-8')
r=subprocess.run(['node','--check',str(out)], text=True, capture_output=True)
print('node_check_return', r.returncode)
print(r.stderr[-4000:])
raise SystemExit(r.returncode)
PY
```

### 结果

```text
size 3828773 sha256 e8b45b0218d99ea8da2ed95e4d651aefcb15a4301c3b3f1265e10b6dc83167c7
inline_scripts 14 external_http_refs [] count 0
node_check_return 0
```

结论：HTML 可被 Python HTMLParser 解析；14 个内联脚本均被识别；未发现外部 HTTP/HTTPS 引用；最后一个业务内联脚本通过 `node --check`。第三方 vendor 脚本块未使用 Node 直接检查，避免其历史控制字符被误判；浏览器实际加载由下方 Playwright 冒烟覆盖。

## 2. 浏览器冒烟测试

### 测试脚本

`upgrade-versions/versions/v1.9.0/smoke_test.py`

### 命令

```bash
python3 "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.9.0/smoke_test.py"
```

### 覆盖项

1. 页面版本标识为 `v1.9.0`，新增主题、搜索、排序、进度明细和重试控件均存在。
2. 深色模式：
   - 点击后 `document.documentElement.dataset.theme === "dark"`；
   - `body` 计算背景色为 `rgb(20, 24, 28)`；
   - `wb-image-pdf-theme-v1=dark` 写入 localStorage；
   - 刷新后保持深色；
   - 英文切换后按钮文案为 `Light mode`。
3. 文件搜索与排序：
   - 排序偏好写入 `wb-image-pdf-file-sort-v1`，刷新后恢复；
   - 名称 Z–A 展示顺序正确；
   - 搜索 `alpha` 后仅显示 1 个文件，计数包含“显示 1”；
   - 清空搜索并恢复默认顺序后，展示顺序回到导入顺序。
4. 批量生成与进度明细：
   - 3 个输入文件中 2 个有效 PNG、1 个损坏 PNG；
   - 首次生成得到 2 个成功 PDF 和 1 个失败结果；
   - 进度明细显示“已完成 3/3”；
   - 无失败时重试按钮禁用，存在失败时启用。
5. 失败诊断复制：
   - 点击失败行“复制错误”；
   - 剪贴板包含 `v1.9.0`、`broken.png`、`错误` 和归一化错误“图片已损坏”；
   - 状态条显示复制成功。
6. 失败项一键重试：
   - 测试中临时将损坏文件的转换调用恢复为有效 PNG 转换；
   - 点击“重试失败项”后仅重跑失败项；
   - 最终成功 PDF 链接数为 3，失败行数为 0，重试按钮恢复禁用；
   - 重试进度明细显示“已完成 1/1”。
7. 页面错误检查：收集 `pageerror` 和非预期 `console.error`；损坏 PNG 的预期转换器解码日志已在测试中过滤。

### 失败与修复记录

1. 第一次运行失败：

```text
AssertionError: assert "not a real png" in clipboard
```

实际剪贴板诊断为：

```text
图片型PDF水印工具 v1.9.0 错误诊断
源文件: broken.png
输出文件: broken.png.pdf
时间: 2026-11-29T15:17:58.314Z
错误: 图片已损坏，无法读取
```

原因：测试错误地期望原始文件文本出现在诊断中；产品按设计将底层解码错误归一化为中文用户提示。修复测试断言为验证归一化错误，未修改产品错误处理。

2. 第二次运行失败：

```text
console.error: [Converter] 原始错误: Error: 图片解码失败 ...
```

原因：损坏 PNG 负向用例触发转换器预期日志，测试最初将所有 `console.error` 都视为失败。修复测试过滤器，仅排除已知的损坏图片解码负向日志，真实页面脚本错误仍会导致失败。

3. 第三次运行结果：

```text
SMOKE_TEST_PASSED
```

## 3. 回归与约束核对

- 保持单文件 HTML、原生 JS、CSS/JS/图标内联，无构建步骤。
- 静态检查外部 HTTP/HTTPS 引用数为 0，符合 `file://` 双击离线使用约束。
- 保留中英文切换、PDF/图片/文件夹/ZIP/水印、配置导入导出、CSV、自定义模板、快捷键和粘贴导入等既有能力。
- 未执行生产部署、强制推送、公开发布、支付、凭据修改或对外消息发送。
- 未删除用户原始文件；v1.5 基线和历史版本 HTML 均保留。

## 4. 已知限制

- 本次未做完整无障碍键盘导航重构，仅补充主题按钮 aria 状态和进度区域 `aria-live`。
- 失败重试依赖浏览器内现有文件队列；若失败项对应源文件已被用户移除，会提示源文件不在列表中，不伪造重试成功。
- 深色模式已覆盖主要组件，后续新增复杂组件时仍需检查硬编码颜色和对比度。
- 浏览器下载场景下的输出冲突策略（跳过/覆盖）未在本版本实现，需后续结合 ZIP 与逐个下载语义单独设计。

## 5. 结论

v1.9.0 五项入选方案均已实现，并通过静态语法/离线引用检查与 Chromium Playwright 端到端冒烟测试。测试中发现的两次失败均为测试断言/日志过滤问题，已真实记录并修复；未发现产品主流程 pageerror。版本可归档为成功版本。
