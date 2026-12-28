# 验证报告：v1.6.0

## 验证环境

- 时间：2026-11-29 21:39（Asia/Shanghai）
- 环境：云端 Linux VM
- 运行时：Python 3.12.11、Node v22.23.4、Chromium 146.0.7680.31、Playwright Python/Node 可用
- 项目路径：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版`

## 基线与产物哈希

| 文件 | 大小 | SHA-256 |
|---|---:|---|
| v1.5.0 基线 HTML | 3,774,007 bytes | `ebe8e6d694f72265bed7e7abccc38e7dfaabf452d00b771d447455e4a35d4bae` |
| v1.6.0 工作 HTML | 3,781,070 bytes | `d63957a86682df0071509a18502834007afca13492fef7cbd12168ea5119b6fc` |
| v1.6.0 版本化 HTML | 与工作 HTML 相同 | `d63957a86682df0071509a18502834007afca13492fef7cbd12168ea5119b6fc` |

## 执行结果

| 检查 | 命令/方式 | 结果 |
|---|---|---|
| 内联脚本语法 | 提取 13 个 `<script>` 块后逐个执行 `node --check` | 通过，输出 `ALL_JS_SYNTAX_OK` |
| HTML 解析 | Python `html.parser.HTMLParser` | 通过，`html_parser_errors: []` |
| 离线约束 | 统计 `src/href="http(s)://"` | 通过，外部 HTTP 引用数为 0 |
| 关键功能标记 | 检查 `wmPreset`、`wmResetBtn`、`WM_PRESETS`、`restoreWmSettings`、`v1.6.0` | 全部存在 |
| 浏览器冒烟 | `python3 upgrade-versions/versions/v1.6.0/smoke_test.py` | 通过，输出 `SMOKE_TEST_PASSED` |
| Git 状态 | `git rev-parse --is-inside-work-tree` | 项目不是 Git 仓库，使用版本快照归档 |

## Playwright 冒烟覆盖

1. 页面通过 `file://` 加载，版本标识显示 `v1.6.0`。
2. 模板下拉框包含 5 个选项，默认选中“内部使用”。
3. 选择“机密文件”后，文字、字号、间距、透明度、角度和颜色同步更新。
4. 手动修改水印文字后，模板自动切换为“自定义”。
5. 刷新页面后，上次文字和自定义状态从 localStorage 恢复。
6. 点击“恢复默认”后，回到 v1.5 默认内部使用参数。
7. 中英文切换正常，英文界面显示 `Watermark Preset`。
8. 导入临时 PNG 后出现预览画布，开始生成后出现 PDF 下载链接和 ZIP 链接。
9. 结果摘要包含“成功 1”，无失败结果行，未捕获 pageerror。

## 验收标准核对

- [x] 中文和英文界面均能显示模板选择器、模板选项和重置按钮。
- [x] 选择模板后所有水印字段同步更新。
- [x] 手动修改后下拉框显示“自定义”。
- [x] 刷新后参数恢复；localStorage 不可用时保留默认降级路径。
- [x] 恢复默认回到 v1.5 参数。
- [x] 不新增外部脚本、样式或网络请求。
- [x] 文件选择、预览、生成、PDF/ZIP 下载链接主流程通过浏览器冒烟。
- [x] 最终 HTML 可通过 `file://` 直接打开。

## 失败与修复

- 实施过程中两次多行 Edit 因文件换行匹配问题未命中，已改用单行精确替换完成，未影响最终代码。
- 浏览器测试一次通过，未发现需要修复的功能缺陷。

## 回滚方式

- 原始 v1.5.0 文件保留在项目根目录：`图片型PDF水印工具_离线版_v1.5.html`。
- v1.5.0 源码快照：`upgrade-versions/versions/v1.5.0/code-snapshot.tar.gz`。
- 若 v1.6.0 需要回滚，用 v1.5.0 HTML 覆盖工作主文件 `图片型PDF水印工具_离线版.html`，并在新版本记录中说明回滚原因。

## 未覆盖风险

- 未在真实 Android/iOS WebView 中执行触摸和系统分享测试；本轮使用桌面 Chromium 验证核心 DOM 与生成流程。
- 未使用大型 PDF/Office 文件做性能压测；本版本未修改转换引擎，回归风险主要集中在表单状态层。
