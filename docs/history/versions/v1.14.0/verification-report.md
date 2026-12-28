# v1.14.0 验证报告

- 版本号：v1.14.0
- 触发性质：第 6 次定时触发（计划 7 次）
- 验证时间：2026-12-04 23:20–23:24（Asia/Shanghai）
- 基线版本：v1.13.0
- 最终 HTML：`pdf-watermark-tool_v1.14.0.html`
- 最终 HTML 大小：3,291,852 bytes
- 最终 HTML SHA-256：`cf9d6fef6bc0e0c466707211a2c891570827913a7fad586c67010566af2c3edd`
- 运行环境：云电脑 Linux，Node.js v22.23.4，Python 3.12.11，Playwright Python，Chromium `/usr/local/bin/chromium`

## 1. 静态检查

命令：

```bash
python3 - <<'PY'
import re, pathlib, subprocess, sys
html=pathlib.Path('pdf-watermark-tool.html').read_text(encoding='utf-8')
blocks=re.findall(r'<script\b(?![^>]*\bsrc=)[^>]*>(.*?)</script>', html, flags=re.S|re.I)
print(f'inline script blocks: {len(blocks)}')
failed=0
for i,code in enumerate(blocks,1):
    p=pathlib.Path(f'/tmp/v114-final-block-{i}.js')
    p.write_text(code, encoding='utf-8')
    r=subprocess.run(['node','--check',str(p)],capture_output=True,text=True)
    if r.returncode:
        failed+=1
        print(f'BLOCK {i} FAILED')
        print(r.stderr[:4000])
    else:
        print(f'block {i}: OK ({len(code)} chars)')
ext_src=re.findall(r'<script\b[^>]*\bsrc=["\']([^"\']+)', html, flags=re.I)
ext_link=[u for u in re.findall(r'<link\b[^>]*\bhref=["\']([^"\']+)', html, flags=re.I) if not u.startswith('data:')]
ext_css_url=re.findall(r'url\(\s*["\']?(https?:)?//', html, flags=re.I)
print('external script src:', ext_src)
print('external non-data link href:', ext_link)
print('external css url():', len(ext_css_url))
print('STATIC_CHECK_PASSED' if failed == 0 and not ext_src and not ext_link and not ext_css_url else 'STATIC_CHECK_FAILED')
sys.exit(1 if failed or ext_src or ext_link or ext_css_url else 0)
PY
```

真实结果：

- 13 个内联 script 块全部 `node --check` 通过。
- 外部 script src：0。
- 外部非 data URI link href：0。
- 外部 CSS `url()`：0。
- 结果：`STATIC_CHECK_PASSED`。

完整输出：`static-check-output.txt`。

## 2. v1.14.0 专项浏览器冒烟

命令：

```bash
python3 upgrade-versions/versions/v1.14.0/smoke_test.py
```

真实结果：

```text
SMOKE_TEST_PASSED
```

完整输出：`smoke-output.txt`。

覆盖内容：

1. **本地运行历史统计仪表盘**：通过独立浏览器上下文注入 2 条本地历史，打开历史面板后断言 9 个统计卡片，验证运行次数、成功数/总数/成功率、失败数和总耗时。
2. **批量进度 ETA/速率**：延迟 `Converter.fileToCanvases` 模拟长批次，生成过程中等待 `#progressEta` 出现“预计剩余”，完成后 ETA 清空。
3. **ZIP 扁平化目录选项**：构造两个位于 `sub1/`、`sub2/` 下的同名 `alpha.png` 虚拟文件；开启扁平化后生成并下载 ZIP，使用 `zipfile` 回读，断言条目无目录分隔符、共 2 个条目且重名自动编号；重载后复选框状态从本地配置恢复。
4. **选中 ZIP 扁平化**：勾选成功结果后下载选中 ZIP，回读断言仅 1 个 PDF 条目且无目录路径。
5. **文件队列拖拽排序**：使用 Playwright 原生拖拽，必要时回退到合成 DragEvent；断言队列顺序由 `alpha.png,zeta.png` 变为 `zeta.png,alpha.png`。
6. **输入队列勾选与仅处理选中文件**：全选框状态、单行勾选状态、半选状态、仅生成勾选文件和结果行数均被验证。
7. **基础约束**：版本标识为 v1.14.0，中英文新文案可切换，移动端 390px 视口无横向溢出，无 pageerror，无外部 HTTP/HTTPS 请求。

## 3. 既有能力回归冒烟

命令：

```bash
python3 upgrade-versions/versions/v1.14.0/regression-smoke_test.py
```

真实结果：

```text
SMOKE_TEST_PASSED
```

完整输出：`regression-output.txt`。

回归脚本由 v1.13.0 复制并将版本断言更新为 v1.14.0，覆盖：

- 中英文切换与快捷键帮助；
- 导入预检、重复文件、空文件和不支持格式；
- PNG 批量生成、损坏文件失败、失败重试按钮状态；
- 结果筛选、关键词搜索和筛选偏好持久化；
- 移动端视口与主要按钮尺寸；
- 协作式停止和文件边界等待；
- 既有 PDF/ZIP/CSV/图片查看器等能力未被破坏。

## 4. 测试过程与修复记录

- 专项测试首次失败于历史统计初始化脚本：`add_init_script` 中传入未调用的箭头函数，localStorage 未写入；改为立即执行函数后通过。
- 第二次失败于 ZIP 条目名断言：测试预期 `alpha.pdf`，实际按现有 `{original}.pdf` 模板为 `alpha.png.pdf`；修正断言为验证扁平化和重名编号，不改变产品命名规则。
- 第三次失败于重载后点击“清空”：File 对象不跨刷新持久化，空队列下清空按钮禁用；测试改为重载后重新导入文件。
- 补充选中 ZIP 扁平化断言后完整重跑，专项冒烟通过。
- 以上均为测试脚本问题；产品 HTML 在静态检查后未再修改。

## 5. 未覆盖与风险

- 未在真实 Windows/macOS/Android 浏览器中手工点击验证；云端使用 Chromium 无头浏览器覆盖主要 DOM、下载、事件和离线行为。
- 拖拽排序在无头 Chromium 中优先使用 Playwright 原生拖拽，失败时使用合成 DragEvent 兜底；真实触屏设备仍保留按钮排序作为可用路径。
- ETA 为本地估算，未对所有 PDF/图片组合做性能基准。
- 本地 Windows F 盘备份状态在云端归档完成后单独执行并记录；若环境离线或哈希不一致，将在 `run-log.json` 和版本 README 中如实标记，不影响云端版本成功状态。

## 6. 结论

v1.14.0 五个入选方案均已实现并通过专项浏览器冒烟；v1.13.0 回归冒烟和 13 个内联脚本静态检查均通过。未发现未处理的 pageerror、外部网络请求或语法错误，具备归档和交付条件。
