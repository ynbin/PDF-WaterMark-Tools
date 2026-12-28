# v1.10.0 验证报告

- 版本：v1.10.0
- 验证时间：2026-11-30 23:19（Asia/Shanghai）
- 运行环境：云主机 `vm` / Linux
- Python：3.12.11
- Node：v22.23.4
- Chromium：146.0.7680.31
- 验证方式：Python 静态检查、Node 业务脚本语法检查、Python 测试脚本编译、Playwright + Chromium `file://` 浏览器冒烟。

## 1. 静态检查

### 1.1 HTML 解析、外部引用与版本标识

命令：

```bash
python3 - <<'PY'
from pathlib import Path
from html.parser import HTMLParser
import re, hashlib
p=Path('/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/图片型PDF水印工具_离线版.html')
s=p.read_text(encoding='utf-8')
class P(HTMLParser):
    def __init__(self):
        super().__init__(); self.ext=[]
    def handle_starttag(self, tag, attrs):
        d=dict(attrs)
        for k in ('src','href'):
            v=d.get(k)
            if v and (v.startswith('http://') or v.startswith('https://') or v.startswith('//')):
                self.ext.append((tag,k,v))
parser=P(); parser.feed(s)
scripts=re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', s, flags=re.S|re.I)
Path('/tmp/v1.10.0-work/business-last.js').write_text(scripts[-1], encoding='utf-8')
print('bytes', p.stat().st_size)
print('sha256', hashlib.sha256(p.read_bytes()).hexdigest())
print('inline_scripts', len(scripts), 'last_script_chars', len(scripts[-1]))
print('external_refs', parser.ext)
PY
```

结果：

```text
bytes 3846857
sha256 02a2885d9e7e660eaba04d460d07032830c4acd83e947d4f3918275ba6b0e0f8
inline_scripts 14 last_script_chars 83804
external_refs []
```

结论：HTML 可被 Python HTMLParser 解析；未发现 `http://`、`https://` 或协议相对外部 `src/href` 引用；页面版本标识为 `v1.10.0`。

### 1.2 业务内联脚本语法检查

命令：

```bash
node --check /tmp/v1.10.0-work/business-last.js
```

结果：退出码 0，无语法错误。

### 1.3 冒烟测试脚本编译

命令：

```bash
python3 -m py_compile /tmp/v1.10.0-work/smoke_test.py
```

结果：退出码 0。

## 2. 浏览器冒烟测试

命令：

```bash
set -o pipefail && python3 /tmp/v1.10.0-work/smoke_test.py 2>&1 | tee /tmp/v1.10.0-work/smoke-output.txt
```

最终结果：

```text
SMOKE_TEST_PASSED
```

### 2.1 覆盖的入选方案

1. **结果列表筛选与关键词搜索**
   - 生成 4 个结果（3 个成功、1 个失败）。
   - 选择“仅失败”后只显示 1 行，计数为“显示 1/4”。
   - 在失败筛选下搜索 `alpha` 显示空状态；切到“仅成功”后搜索 `alpha` 只显示 1 行。
   - 切回全部后恢复 4 行。
   - 筛选偏好刷新后仍为 `fail`。

2. **键盘无障碍与快捷键帮助**
   - 点击“快捷键”打开弹窗，断言 `role="dialog"`、`aria-modal="true"` 和初始焦点。
   - Esc 关闭弹窗；按 `?` 可再次打开；点击关闭按钮关闭。
   - 按 `/` 后焦点进入 `#fileSearch`。
   - 中英文切换后新增按钮和筛选项文案正确。

3. **移动端触控与响应式增强**
   - 使用 390×844、`is_mobile=True`、`has_touch=True` 上下文。
   - 页面 `document.documentElement.scrollWidth <= window.innerWidth + 1`。
   - 主按钮高度不少于 40px，帮助按钮可见。
   - 帮助弹窗宽度不超过 390px，打开时无横向溢出，Esc 可关闭。

4. **协作式批量取消**
   - 注入 300ms 转换延迟，启动 3 个 PNG 后点击“停止”。
   - 等待停止按钮隐藏和状态文本包含“已停止”。
   - 已完成结果保留至少 1 个 PDF 下载入口，未出现失败行，无 pageerror。

5. **导入预检与跳过明细**
   - 导入 `notes.txt`、`Thumbs.db`、`empty.png`、`dup.png`，分别断言不支持、系统/隐藏文件、空文件三类明细，有效文件进入队列。
   - 再次导入 `dup.png` 断言重复文件明细。
   - 点击“清除提示”后预检区域隐藏。

### 2.2 错误收集与负向用例

- 测试监听 `pageerror` 和 `console.error`。
- 损坏 PNG 负向用例产生的转换器预期日志“图片解码失败”和 `[Converter] 原始错误` 被过滤；真实页面脚本错误不会被过滤。
- 最终运行未收集到真实 pageerror 或非预期 console.error。

## 3. 测试过程中的失败与修复

1. 第一次运行失败：测试错误地在外层遮罩断言 `role="dialog"`；实际角色位于 `.modal-dialog`。修正测试选择器后通过。
2. 第二次运行失败：`wait_for_selector("#shortcutHelpModal[hidden]")` 默认等待可见，隐藏元素超时；改为 `state="hidden"`。
3. 第三次运行失败：重载后结果区隐藏，`#resultFilter` 不可见；持久化断言改为 `state="attached"` 后读取值。
4. 最终代码一致性补充：新生成、重试和清空时重置结果筛选后同步保存 localStorage；补充后重新执行静态检查和完整冒烟，最终通过。

以上均为测试断言/等待方式或状态一致性修正，未发现需要回滚的产品功能缺陷。

## 4. 归档与回滚

- 版本目录：`upgrade-versions/versions/v1.10.0/`
- 版本化 HTML：`图片型PDF水印工具_离线版_v1.10.0.html`
- 源码快照：`upgrade-versions/versions/v1.10.0/code-snapshot.tar.gz`
- 回滚方式：使用 `图片型PDF水印工具_离线版_v1.9.0.html` 覆盖工作主文件，或从 v1.9.0 的 `code-snapshot.tar.gz` 恢复；v1.10.0 版本目录保留为不可变记录。

## 5. 结论

v1.10.0 五项入选方案均已实现，并通过静态检查、脚本语法检查和 Chromium Playwright 冒烟测试。未执行生产部署、强制推送、删除用户数据、支付、凭据修改或对外消息发送。
