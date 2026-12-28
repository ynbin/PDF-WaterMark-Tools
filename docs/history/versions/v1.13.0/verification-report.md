# v1.13.0 验证报告

- 版本：v1.13.0
- 触发性质：第 5 次定时触发（计划 7 次）
- 验证时间：2026-12-03 23:06 后（Asia/Shanghai）
- 被测文件：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 版本化文件：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool_v1.13.0.html`
- HTML 大小：3,277,389 bytes
- HTML SHA-256：`1063c7fca9b40b745d720a18d22888df8c977b198f009cf2b755067014af1d1d`

## 1. 静态检查

### 内联脚本语法

命令：

```bash
cd /home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版
python3 - <<'PY'
from pathlib import Path
import re
p=Path('pdf-watermark-tool.html')
s=p.read_text(encoding='utf-8')
blocks=re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', s, flags=re.S|re.I)
for i,b in enumerate(blocks):
    Path(f'/tmp/v113-final-block-{i}.js').write_text(b, encoding='utf-8')
print(f'extracted={len(blocks)}')
PY
for f in /tmp/v113-final-block-*.js; do node --check "$f" || exit 1; done
```

结果：

- 共提取 13 个内联 script 块。
- 全部 13 个内联脚本块 `node --check` 通过。
- 静态扫描 `src/href` 外部 HTTP/HTTPS 引用：0 个。
- 静态扫描 CSS `url()` 外部 HTTP/HTTPS 引用：0 个。

真实输出保存在：`upgrade-versions/versions/v1.13.0/static-check-output.txt`。

## 2. v1.13.0 专项浏览器冒烟

命令：

```bash
cd /home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版
python3 upgrade-versions/versions/v1.13.0/smoke_test.py
```

结果：`SMOKE_TEST_PASSED`

真实测试输出保存在：`upgrade-versions/versions/v1.13.0/smoke-output.txt`。

覆盖项：

1. 页面版本标识为 `v1.13.0`。
2. 新增命名预览、多页预览、焦点陷阱和 ARIA 控件均存在。
3. 中英文切换可显示新增命名预览文案。
4. 逐文件命名预览可显示 2 个文件；`rename` 策略下第二个输出为 `same(2).pdf`，`skip` 策略显示“将跳过”，`overwrite` 策略显示“将覆盖”。
5. 两页 PDF 预览可切换到第 2 页，页码标签为 `2/2`，画布成功渲染；放大到 110%、复位到 100%、上一页回到 `1/2`。
6. 生成 1 个 PNG 成功后，CSV 下载内容包含 `源文件大小字节`、`输出页数或图片数`、`生成时间`，并包含源文件名和非零源文件大小。
7. 结果详情弹窗、应用内 PDF 查看器和图片查看器均具备 `role="dialog"`/`aria-modal="true"`；Tab 键焦点保持在弹层内部。
8. 清空文件时，旧结果 PDF 的 Blob URL 被 `URL.revokeObjectURL` 释放。
9. 移动端 390px 视口下，展开命名预览后面板无横向溢出。
10. 浏览器运行期间无 pageerror，无外部 HTTP/HTTPS 请求。

### 测试过程中的失败与修复

- 专项冒烟首次运行即通过，未出现需要修复的测试失败。
- 测试中的 CSV 断言使用真实下载文件回读，未伪造 CSV 内容；Blob 清理断言通过包装 `URL.revokeObjectURL` 记录真实调用。

## 3. 既有能力回归冒烟

命令：

```bash
cd /home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版
python3 upgrade-versions/versions/v1.13.0/regression-smoke_test.py
```

结果：`SMOKE_TEST_PASSED`

真实测试输出保存在：`upgrade-versions/versions/v1.13.0/regression-output.txt`。

回归脚本由 v1.12.0 复制并将版本断言更新为 `v1.13.0`，覆盖既有文件导入、水印、生成、ZIP、CSV、结果筛选、历史、图片查看器、移动端、快捷键、导入预检和协作式停止等流程。

## 4. 离线、安全与兼容性确认

- 未新增外部 CDN、服务端接口、账号、付费 API 或构建步骤。
- 未执行文件上传；浏览器测试中的外部请求断言为 0。
- 新增功能使用原生 JS、内联 CSS 和现有内联 pdf.js。
- 保留中英文切换、PDF/图片/文件夹/ZIP/水印、CSV、配置导入导出、结果筛选、运行历史、冲突策略、选中 ZIP、移动端、协作式停止、队列排序、暂停、体检、结果详情和应用内 PDF 预览能力。
- 未执行 git push、生产发布、公开发布、支付、凭据修改或对外消息发送。
- 未删除用户原始 v1.5 基线和历史版本目录。

## 5. 本地 Windows 备份

- 环境：`MYREMOTEPC`（Windows PowerShell 7.6.4）
- 目标目录：`F:\我的小程序\pdf-watermark-tool`
- 状态：`success`
- 尝试时间：2026-12-03T23:26:00+08:00
- 完成时间：2026-12-03T23:27:15+08:00
- 校验方式：`Invoke-WebRequest` 下载后使用 `Get-FileHash -Algorithm SHA256`，与云端 `sha256sum` 比对。

首次下载并校验一致的文件：

| 本地路径 | 字节数 | SHA-256 |
|---|---:|---|
| `pdf-watermark-tool_v1.13.0.html` | 3,277,389 | `1063c7fca9b40b745d720a18d22888df8c977b198f009cf2b755067014af1d1d` |
| `readme-（v1.13.0）.md` | 6,893 | `6ae2d3a6349de3b4b8fb0d39fca95f0da27252f35248a604de02a9dbe40b0ac3` |
| `v1.13.0-reports/verification-report.md` | 4,702 | `8d6c4241dd7baa12729294d7b69711f7c7dfe7f98970fca3dacb3f157fdd3ae1` |
| `v1.13.0-reports/implementation-notes.md` | 8,059 | `8011e258f88fa8838081d1655666ed11b6448257238fe1f350038243695f5c28` |
| `v1.13.0-reports/smoke-output.txt` | 18 | `e69fd31251079d01f18cc667c3a127cdb2dfb4d54df084943c9d6ef29abc77a0` |
| `v1.13.0-reports/regression-output.txt` | 18 | `e69fd31251079d01f18cc667c3a127cdb2dfb4d54df084943c9d6ef29abc77a0` |
| `v1.13.0-reports/static-check-output.txt` | 136 | `eef7a968f3467d796877e7c12d21996b84b42a08335109a65d61bfed2ee31769` |
| `v1.13.0-reports/manifest.json` | 1,537 | `cc753b739674753f4de3a42d059aada476c599c6ad7b201b170e1231869737fc` |
| `v1.13.0-reports/upgrade-plan.md` | 11,783 | `c33c7d938f217630f7f06e29f6ce160bf16cce25172373d94adbbb9d5a4e7366` |

首次下载的 README、验证报告和实施记录尚未包含本节最终备份说明；云端补充记录后，最终版将按冲突保护规则另存为 `_retry` 文件，不覆盖首次下载文件。HTML 未发生变化，无需重复下载。

## 6. 结论

v1.13.0 五个入选方案均已实现并通过专项浏览器冒烟；既有能力回归冒烟通过；静态语法检查通过。当前版本可作为第 5 次定时触发的成功版本归档。
