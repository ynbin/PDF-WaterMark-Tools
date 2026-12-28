# 验证报告：v1.7.0

## 验证环境

- 时间：2026-11-29 21:55（Asia/Shanghai）
- 环境：云端 Linux VM
- 运行时：Python 3.12.11、Node v22.23.4、Chromium 146.0.7680.31、Playwright Python
- 项目路径：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版`

## 基线与产物哈希

| 文件 | 大小 | SHA-256 |
|---|---:|---|
| v1.6.0 工作/版本化 HTML | 3,781,070 bytes | `d63957a86682df0071509a18502834007afca13492fef7cbd12168ea5119b6fc` |
| v1.7.0 工作 HTML | 3,795,768 bytes | `afaec695dfa46cd7a8baf80231a17ca892b6b44cf9c239185983dbc3dbd17d21` |
| v1.7.0 版本化 HTML | 3,795,768 bytes | `afaec695dfa46cd7a8baf80231a17ca892b6b44cf9c239185983dbc3dbd17d21` |

## 执行结果

| 检查 | 命令/方式 | 结果 |
|---|---|---|
| 内联脚本语法 | 提取 13 个 `<script>` 块后逐个执行 `node --check` | 通过，输出 `ALL_JS_SYNTAX_OK` |
| HTML 解析 | Python `html.parser.HTMLParser` | 通过，`html_parser_errors: []` |
| 离线约束 | 统计 `src/href="http(s)://"` | 通过，外部 HTTP 引用数为 0 |
| 关键功能标记 | 检查 `pdfNameTemplate`、`zipNameTemplate`、`pdfNamePreset`、`nameResetBtn`、`NAME_SETTINGS_KEY`、`renderNameTemplate`、`v1.7.0` | 全部存在 |
| 浏览器冒烟 | `python3 upgrade-versions/versions/v1.7.0/smoke_test.py` | 通过，输出 `SMOKE_TEST_PASSED` |
| Git 状态 | `git rev-parse --is-inside-work-tree` | 项目不是 Git 仓库，使用版本快照归档 |

## Playwright 冒烟覆盖

1. 页面通过 `file://` 加载，版本标识显示 `v1.7.0`。
2. PDF 模板默认为 `{original}.pdf`，ZIP 模板默认为 `图片型PDF水印工具_{date}_{time}.zip`。
3. 命名示例区域显示 PDF 与 ZIP 示例。
4. 选择“原名-水印”快捷模板后，PDF 模板变为 `{name}-watermarked.pdf`，示例同步变为 `示例文件-watermarked.pdf`。
5. 手动改为日期模板后，快捷模板切换为“自定义”。
6. 刷新页面后，日期模板和自定义状态从 localStorage 恢复。
7. 点击“恢复命名默认”后，PDF 与 ZIP 模板回到默认值，快捷项回到 `original`。
8. 输入包含 `/` 的非法模板后，错误提示出现且开始生成按钮禁用；改回合法模板后错误清空。
9. 英文界面显示 `PDF:` 示例和 `Name-watermarked` 快捷模板文案，切回中文正常。
10. 导入临时 PNG 后出现预览画布，生成完成后出现 PDF 下载链接和 ZIP 链接。
11. 结果 PDF 的 `download` 属性为 `smoke-smoke.pdf`，ZIP 的 `download` 属性匹配 `smoke-zip_YYYYMMDD_HHMMSS.zip`。
12. 结果摘要包含“成功 1”，无失败结果行，未捕获 pageerror。

## 验收标准核对

- [x] 中文和英文界面均能显示 PDF 模板、ZIP 模板、快捷模板、示例和错误文案。
- [x] 默认 PDF 模板为 `{original}.pdf`，默认 ZIP 模板保持既有时间戳风格。
- [x] 选择快捷模板后输入框和示例同步更新。
- [x] 手动修改模板后快捷模板变为“自定义”，刷新后设置恢复。
- [x] 非法模板会被校验并阻止生成；合法模板可正常生成。
- [x] 生成结果行的下载文件名符合模板；ZIP 按钮下载名符合 ZIP 模板。
- [x] 文件夹子目录结构由既有路径逻辑保留，模板只作用于文件名部分。
- [x] 不新增外部网络引用，HTML 仍为单文件离线可用。
- [x] 内联 JS 语法检查通过，Playwright 冒烟测试通过。
- [x] README、CHANGELOG、INDEX、run-log、manifest 和源码快照完整归档。

## 失败与修复

- 实施过程中未出现浏览器测试失败；最终冒烟一次通过。
- 编辑过程中多行 Edit 偶发匹配失败，已改用单行锚点完成，未影响最终代码。

## 回滚方式

- 原始 v1.6.0 文件保留在项目根目录：`图片型PDF水印工具_离线版_v1.6.0.html`。
- v1.6.0 源码快照：`upgrade-versions/versions/v1.6.0/code-snapshot.tar.gz`。
- 若 v1.7.0 需要回滚，用 v1.6.0 HTML 覆盖工作主文件 `图片型PDF水印工具_离线版.html`，并在新版本记录中说明回滚原因。

## 未覆盖风险

- 未在真实 Android/iOS WebView 中执行触摸、系统分享和下载管理器测试；本轮使用桌面 Chromium 验证核心 DOM、生成和下载属性。
- 未使用大型文件夹做性能压测；本版本未修改转换引擎和 ZIP 打包算法，主要风险集中在文件名渲染与表单状态层。
