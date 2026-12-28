# v1.8.0 验证报告

- 版本：v1.8.0
- 验证时间：2026-11-29（Asia/Shanghai）
- 验证环境：云主机 `vm` / Linux
- Node：v22.23.4
- Python：3.12.11
- Chromium：146.0.7680.31
- 验证对象：`图片型PDF水印工具_离线版.html`
- 最终 SHA-256：`21d52a43d631cb4b503929e3f7ca9040ab64babe850a882ad7aabafef7885bf0`

## 1. 自动化冒烟测试

命令：

```bash
python3 upgrade-versions/versions/v1.8.0/smoke_test.py
```

结果：

```text
SMOKE_TEST_PASSED
```

测试使用临时 PNG 和 Playwright + Chromium 以 `file://` 加载页面，覆盖：

1. 页面版本标识为 `v1.8.0`。
2. 自定义水印模板保存、导出配置、刷新恢复、下拉选择和删除。
3. 配置导出 JSON 包含 `app`、`schema` 和自定义模板。
4. 非法 JSON 导入被拒绝并显示错误状态。
5. 合法配置导入后恢复语言、DPI、水印参数、命名模板和自定义模板。
6. 粘贴 PNG 文件进入文件列表并触发预览。
7. `Ctrl/Cmd + Enter` 触发生成并得到 PDF 结果。
8. 结果统计包含总输出体积和耗时。
9. CSV 下载成功，文件以 UTF-8 BOM 开头，包含原始路径、输出路径和成功状态。
10. `Esc` 可关闭图片查看器。
11. 页面加载和交互过程中无未过滤的 `pageerror`。

## 2. 静态检查

### 2.1 业务脚本语法

提取最后一个内联业务脚本块并执行：

```bash
node --check /tmp/pdf-tool-v180-final/script_12.js
```

结果：

```text
APP_JS_SYNTAX_OK
```

### 2.2 HTML 解析与离线引用

```python
from html.parser import HTMLParser
# HTMLParser.feed(...)
# 统计 (?:src|href)\s*=\s*["']https?://
```

结果：

```text
html_parser_errors []
external_http_refs 0
version v1.8.0
FINAL_STATIC_OK
```

说明：页面共 13 个内联 `<script>` 块，无外部 HTTP 引用。第三方 SheetJS 脚本块包含历史控制字符，Node 直接检查该 vendor 块会报 `Invalid or unexpected token`；该现象在 v1.7.0 归档中同样存在，浏览器可正常解析。本次以浏览器冒烟测试作为该 vendor 块的运行验证，业务脚本单独通过 `node --check`。

## 3. 浏览器人工可复现路径

1. 双击或用 Chromium 打开 `图片型PDF水印工具_离线版.html`。
2. 在“② 水印参数”输入模板名称，调整水印文字后点击“保存模板”。
3. 刷新页面，确认模板仍在下拉框中；选择后参数恢复。
4. 在“③ 输出”点击“导出配置”，得到 JSON；修改界面参数后点击“导入配置”选择该 JSON。
5. 复制一张 PNG 到剪贴板，在文件拖拽区按 `Ctrl/⌘ + V`。
6. 按 `Ctrl/⌘ + Enter` 开始生成。
7. 生成完成后查看结果统计，点击“导出结果 CSV”，用 Excel 或文本编辑器打开。
8. 点击结果行“存图片”，打开查看器后按 `Esc` 关闭。

## 4. 缺陷修复记录

- 初次冒烟发现测试脚本对 Playwright `select_option` 返回值断言错误，已修正为校验返回列表。
- 初次冒烟等待 hidden 查看器时误用默认可见等待，已改为等待 `hidden` 属性。
- 实施过程中 Python `splitlines()` 误改 SheetJS 脚本中的控制字符，导致浏览器语法错误；已从 v1.7.0 原样恢复脚本块，恢复后哈希一致，页面 pageerror 清零，完整冒烟通过。

## 5. 结论

v1.8.0 五个入选方案均已实现并通过浏览器冒烟测试；业务脚本语法、HTML 解析和离线引用检查通过。版本可归档为 `completed`。
