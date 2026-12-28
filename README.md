# 图片型 PDF 水印工具 · Image PDF Watermark Tool

把文档、表格、PDF 与图片批量转换成**图片版 PDF**，并把水印直接烧进像素的离线单文件工具。

Single offline HTML file that batch-converts documents, spreadsheets, PDFs and images into image-based PDFs with a burnt-in tiled watermark. No install, no upload, works offline.

适用场景：文件外发前需要固定水印、同时不希望对方选中或复制原文内容的场合。工具不提供任何云端能力，双击 HTML 即可运行。

---

## 目录

- [特点](#特点)
- [快速开始](#快速开始)
- [使用流程](#使用流程)
- [输出与保存](#输出与保存)
- [加密、权限与完整性](#加密权限与完整性)
- [隐私与安全](#隐私与安全)
- [兼容性与已知限制](#兼容性与已知限制)
- [仓库结构](#仓库结构)
- [版本与回滚](#版本与回滚)
- [开发与测试](#开发与测试)
- [许可](#许可)

---

## 特点

**输出形态**

- 逐页栅格化（默认 200 DPI，可调），输出的 PDF 没有文字层，文本无法被选中、复制或检索。
- 水印以 45° 斜向平铺方式烧进像素；水印文字、字号、间距、透明度、角度、颜色均可调。
- 内置「内部使用 / 机密 / 草稿 / 归档」四套模板，支持自定义模板并记忆常用参数。

**输入与批处理**

- 支持 `doc`、`docx`、`xls`、`xlsx`、`csv`、`pdf`、`jpg`、`jpeg`、`png`，可多选、可拖拽、可整文件夹递归导入。
- 文件夹导入保留原有子目录层级；隐藏文件、Office 临时文件与系统垃圾文件会被自动跳过。
- 队列支持手动排序与拖拽排序、按文件边界暂停与继续、处理前队列体检、仅处理勾选项。
- 导入前提供预检明细；对重复内容做指纹检测，并可一键把重复项从勾选中剔除（只改勾选，不删文件）。

**结果与命名**

- 打包下载 ZIP 时中文文件名不乱码；同名结果自动追加 `(2)`，不覆盖已有文件。
- PDF 与 ZIP 文件名支持模板：原名、扩展名、日期、时间、序号、水印文字，设置会自动记忆。
- 结果 CSV 清单、ZIP 输出清单（manifest）、配置 JSON 的导入与导出。
- 结果列表支持 6 种排序，并与筛选统计联动；结果详情展示 SHA-256 与文件大小，可从详情直接下载。
- 应用内 PDF 预览、图片查看器（翻页与缩放）、运行历史面板（状态筛选、关键词搜索、JSON 导入导出、单条删除、CSV 导出）与本地统计仪表盘。

**健壮性与体验**

- 失败项一键重试，失败原因按类别汇总并可复制诊断信息（诊断内容脱敏，不含文件内容与密码）。
- 批量进度显示 ETA 与速率；生成期间可保持屏幕常亮；完成后可发本地通知。
- 生成结束后自动定位到结果区并做焦点管理；遵循 `prefers-reduced-motion` 自动降级动效。
- 移动端触控优化，支持调用相机拍照与相册导入；表单具备 ARIA 语义，结果区有无障碍标签与焦点陷阱处理。
- 中英双语界面：当前版本中英词典各 561 个键，静态检查确认引用零缺失。

---

## 快速开始

1. 从本仓库根目录取 `pdf-watermark-tool.html`（当前版本 v1.28.0）。
2. 复制到 Windows、macOS、Linux 或 Android 任意目录，用现代浏览器打开。
3. 不需要安装 Python、Office、WPS 或任何运行库；断网状态下功能完整。

需要特定旧版本时，从 [`versions/`](versions/) 取对应文件（见[版本与回滚](#版本与回滚)）。

---

## 使用流程

1. 选择文件或文件夹（支持拖拽，包含子目录；也可直接粘贴文件）。
2. 填写水印参数，右侧预览会随输入自动刷新；`Ctrl/⌘ + Enter` 可直接开始生成。
3. 选择 DPI 与输出选项（是否加密、命名模板、ZIP 是否扁平化等）。
4. 点击「开始生成」，在结果区下载 PDF、打包 ZIP 或保存图片。

---

## 输出与保存

| 方式 | 说明 |
|---|---|
| 下载 PDF | 结果行单独下载，或用「逐个下载全部」批量下载 |
| 打包 ZIP | 全部结果打成一个 ZIP，默认保留子目录结构，可开启扁平化 |
| 保存到手机 | 浏览器支持时走系统分享面板 |
| 存图片 | 结果行「存图片」后长按图片保存到相册 |

> 部分国产手机浏览器在飞行模式下会劫持 `<a download>` 并提示网络不可用。此时改用「存图片 → 长按保存到相册」通道，该通道不经过下载管理器。

---

## 加密、权限与完整性

- **AES-256 打开密码**：可选。加密失败不会回退为明文输出。
- **所有者密码与权限声明**：可声明 PDF 的 `/P` 权限位。
- **每文件随机权限密码**：为每个 PDF 生成 16–18 位含大小写、数字与符号的随机所有者密码；打开与打印免密，修改、复制、批注、提取等操作在符合规范的阅读器中需要该密码。密码只存在当次内存，不写入本地存储，详情中掩码显示，可按需导出权限密码清单 CSV。
- **完整性指纹**：对最终 PDF 计算 SHA-256，并在结果详情、结果 CSV、ZIP 清单三处保持一致，便于核对文件是否被替换。

必须清楚的两点边界：

1. `/P` 权限位是建议性声明，符合规范的阅读器会遵守，但无法阻止截图、拍照、打印为 PDF、提取图像或另存副本。
2. AES-256 依赖浏览器 WebCrypto。在 `http://` 明文且非 localhost 的非安全上下文中，应用会自动降级为「不加密」并显示可见提示。

---

## 隐私与安全

- 全部解析、渲染、水印烧录与打包都在本机浏览器内完成，文件不上传任何服务器。
- 脚本、样式、图标全部内联；当前版本经静态检查确认真实标签中的外部 `http(s)` 引用为 0，断网可用。
- 不读写 Cookie、token 与 NAS 凭据；随机密码不做持久化。
- 运行历史只写入本机 localStorage，可在应用内清空。

安全问题的报告方式见 [SECURITY.md](SECURITY.md)。

---

## 兼容性与已知限制

- 桌面端：Chrome、Edge、Firefox、Safari 的近期版本。
- 移动端：Android 浏览器与 WebView、iOS Safari。Android WebView 不支持 `webkitdirectory`，请用多选代替文件夹选择。
- 手机端 AES-256 兼容性取决于系统阅读器版本，较旧阅读器可能无法打开加密 PDF。
- 水印文字过长时斜向平铺可能溢出，当前版本在输入框下方提供实时字数与超长预警。
- 单文件形态决定了没有服务端能力：网页无法直接浏览 NAS 或局域网服务器目录，应用内提供 SMB 与 File Station 两种取文件方式的静态引导。

---

## 仓库结构

```
pdf-watermark-tool/
├─ pdf-watermark-tool.html          当前版本（v1.28.0，双击即用）
├─ versions/                        最近 5 个历史版本 HTML（v1.24.0–v1.28.0）
├─ docs/
│   ├─ usage.md                     使用指南（保存路径、常见问题、故障排查）
│   ├─ upgrade-methodology.md       版本推进方法论（候选评分、验证口径、回滚规则）
│   ├─ releases/                    每版说明（v1.6.0–v1.28.0，v1.5.0 为基线说明）
│   ├─ summaries/                   两个 7 天周期的升级总结
│   └─ history/                     升级过程原始档案
│       ├─ CHANGELOG.md             逐版详细变更记录（原始长文）
│       ├─ INDEX.md                 版本索引
│       ├─ run-log.json             每次触发的运行日志
│       ├─ versions.json            版本元数据
│       ├─ schedule-plan.json       自主升级规则与周期计划
│       └─ versions/                每版的方案、实施记录、验证报告、补丁与测试脚本
├─ tests/
│   ├─ static-check.py              静态检查（内联脚本语法、外部引用、i18n 键一致性）
│   ├─ e2e/                         当前版本专项端到端测试
│   └─ regression/                  回归与冒烟脚本
├─ .github/                         Issue 与 PR 模板
├─ CHANGELOG.md                     规范化变更日志（本仓库维护）
├─ SECURITY.md                      安全模型与报告渠道
├─ CONTRIBUTING.md                  贡献与发布约定
└─ LICENSE                          内部专有（保留所有权利）
```

说明：`docs/history/versions/` 保留了每版的原始测试脚本与补丁脚本，路径常量按当时运行环境写死；`tests/` 下是本仓库整理后的可直接运行副本。

---

## 版本与回滚

- 当前版本 v1.28.0，文件 `pdf-watermark-tool.html`，大小 3,514,090 字节，SHA-256 `c5f1fdb2156d78e99c4b06c6b1322b9df3fec0a2ce0941973c66bec075c2bc3a`。
- 仓库内保留最近 5 个历史版本（v1.24.0–v1.28.0），命名统一为 `pdf-watermark-tool-vX.Y.Z.html`，完整字节数与 SHA-256 见 [`versions/README.md`](versions/README.md)。
- v1.5.0–v1.23.0 不在仓库内，用于控制克隆体积；这些版本的说明仍完整保留在 [`docs/releases/`](docs/releases/)，过程档案在 `docs/history/versions/`，可运行的旧版文件需从原始归档目录取。

回滚到指定版本：

```bash
cp versions/pdf-watermark-tool-v1.27.0.html pdf-watermark-tool.html
```

每个版本的主题与验证结果见 [`docs/releases/`](docs/releases/)；逐版详细记录见 [`docs/history/CHANGELOG.md`](docs/history/CHANGELOG.md)。

---

## 开发与测试

单文件应用没有构建步骤，修改 `pdf-watermark-tool.html` 即完成改动。改完至少跑一遍静态检查：

```bash
python3 tests/static-check.py            # 默认检查仓库根的 pdf-watermark-tool.html
python3 tests/static-check.py path/to.html  # 也可指定文件
```

检查内容：内联脚本逐块 `node --check`、真实标签外部引用数、关键功能符号是否齐备、中英词典键集合是否一致、页面与脚本中的 i18n 引用是否存在。

端到端与回归脚本位于 `tests/e2e/` 与 `tests/regression/`，运行需要 Python 3、Playwright 与 Chromium；脚本内的浏览器路径与输出目录按采集时的 Linux 环境写死，在其他平台运行前需先改这两个常量。回归脚本汇总入口为 `tests/regression/run-all.sh`。

发布新版本的约定见 [CONTRIBUTING.md](CONTRIBUTING.md)。

---

## 许可

内部专有许可，版权人保留所有权利。本软件仅限授权组织内部办公使用，未经书面许可不得对外分发、公开发布或用于商业服务。全文见 [LICENSE](LICENSE)。
