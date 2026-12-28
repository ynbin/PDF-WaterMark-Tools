# 图片型PDF水印工具离线版 v1.11.0 版本 README

## 1. 基本信息

| 项目 | 内容 |
|---|---|
| 版本号 | v1.11.0 |
| 触发时间 | 2026-12-01 23:07:44 至 23:28（Asia/Shanghai） |
| 触发性质 | 第 3 次定时触发（计划 7 次），非手动试运行 |
| 基线版本 | v1.10.0 同版本精简优化版 |
| 基线 SHA-256 | `18b48b8c270b24d24af312b2c523596c43a0cf229d832dc8e7aee3977a0421e2` |
| 版本主题 | 结果选择、冲突策略、运行历史与查看器增强包 |
| 状态 | completed |
| 工作主文件 | `pdf-watermark-tool.html` |
| 版本化 HTML | `pdf-watermark-tool_v1.11.0.html` |
| HTML 大小 | 3,228,774 bytes |
| HTML SHA-256 | `166370e507dcaf5089fc4960ba343c119df38ce2a369117225641fcf32695254` |
| 版本目录 | `upgrade-versions/versions/v1.11.0/` |
| 根目录 README | `readme-（v1.11.0）.md` |
| 归档 README | `upgrade-versions/versions/v1.11.0/readme-（v1.11.0）.md` |
| 回滚基线 | `pdf-watermark-tool_v1.10.0.html` |

## 2. 候选创意与评分

本次共发散 **10 个互不重复候选**，覆盖实用功能、体验效率、健壮性/可测试性和维护性。评分权重为：用户价值 25、可行性 20、回归风险 15、维护成本 10、可测试性 10、安全合规 10、回滚难度 5、工作量收益 5；风险、成本和难度类按越低越好折算得分。

| 排名 | 候选方案 | 总分 | 结论 |
|---:|---|---:|---|
| 1 | 一键恢复全部本地设置：清理本工具已知 localStorage 键并恢复默认界面 | 91 | 入选 |
| 2 | 结果勾选与选中项 ZIP：成功结果可勾选、全选并单独打包 | 90 | 入选 |
| 3 | 批内输出冲突策略：自动编号 / 跳过重复 / 保留后者 | 88 | 入选 |
| 4 | 本地运行历史：仅保存批次摘要，不保存文件内容 | 86 | 入选 |
| 5 | 图片查看器翻页与缩放：上一页/下一页、缩放、复位 | 85 | 入选 |
| 6 | 生成前 DPI/体积估算：按图片尺寸和 DPI 估算页数/体积 | 73 | 顺延：估算误差可能误导用户，后续结合真实引擎元数据再做 |
| 7 | 水印实时预览画布增强 | 74 | 顺延：现有预览区已能渲染水印，重复度较高 |
| 8 | 拖拽文件夹导入增强 | 82 | 不入选：文件夹选择、拖拽和 `webkitRelativePath` 已支持 |
| 9 | 批量暂停/继续 | 65 | 顺延：v1.10 已有协作式停止，暂停状态机回归风险较高 |
| 10 | 自动化冒烟测试脚本固化 | 85 | 不单独入选：v1.10 已有 Playwright 冒烟，本版本继续扩展覆盖 |

### 入选理由

1. **一键恢复全部本地设置（91 分）**：直接解决多组 localStorage 配置分散、用户难以恢复初始状态的问题；实现范围限定在本工具已知键，回滚简单，安全合规风险低。
2. **结果勾选与选中项 ZIP（90 分）**：用户价值高，可复用现有自研 MiniZip 和 blob 下载链路；不需要新依赖，且能与主 ZIP、CSV、筛选搜索共存。
3. **批内输出冲突策略（88 分）**：补齐批量输出命名的最后一块策略缺口；`rename/skip/overwrite` 均能在本地状态机和 ZIP 构建中验证，回归风险可控。
4. **本地运行历史（86 分）**：帮助用户回看批次规模、耗时、成功/失败/跳过和取消状态；只存摘要，不存文件内容或 blob URL，隐私风险低。
5. **图片查看器翻页与缩放（85 分）**：改善多页图片兜底查看体验；纯前端当前页渲染和 CSS 缩放即可实现，可测试性好。

## 3. 关键功能与改动

1. **一键恢复全部本地设置**：输出设置区新增“恢复全部默认设置”按钮；确认后清理水印设置、自定义水印模板、命名设置、主题、文件排序、结果筛选和运行历史等已知 localStorage 键，然后刷新页面。不删除用户已生成文件。
2. **结果勾选与选中项 ZIP**：成功结果行新增复选框，结果工具栏新增全选和“打包选中 ZIP”；选中状态在筛选、搜索和重渲染后保留。选中 ZIP 使用本地 MiniZip 生成真实 `blob:` 下载链接，不联网。
3. **批内输出冲突策略**：命名设置新增 `rename`（自动编号，默认）、`skip`（跳过重复输出）、`overwrite`（允许批内同名，ZIP 中后出现条目覆盖前者）。策略持久化到命名设置，并纳入配置 JSON 导入/导出；失败重试沿用策略，跳过项不进入失败重试。
4. **本地运行历史**：新增 `wb-image-pdf-run-history-v1`，最多保存 20 条批次摘要，包含时间、版本、触发类型、总数、成功、失败、跳过、取消状态、输出字节数、耗时和 ZIP 名称；不保存源文件名、文件内容或 blob URL。输出设置区提供常驻“运行历史”入口、面板和清空操作。
5. **图片查看器翻页与缩放**：查看器改为当前页展示，支持上一页/下一页、页码、50%–300% 缩放、复位、左右方向键翻页和 Esc 关闭；保留当前页图片长按保存能力。
6. **中英文与回归兼容**：新增文案均补齐中英文；命名设置收集、校验、恢复、配置导入导出、结果渲染、ZIP 构建、生成和重试流程均已接入新字段。

## 4. 验证命令与真实结果

### 4.1 内联脚本静态检查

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
```

真实结果：

```text
NODE_CHECK_PASSED blocks=13 bytes=3228774
```

### 4.2 v1.11.0 专项浏览器冒烟

```bash
python3 "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.11.0/smoke_test.py"
```

最终结果：

```text
SMOKE_TEST_PASSED
```

覆盖内容：版本标识、五个新功能控件、中英文、`skip/overwrite` 冲突策略、选中 ZIP 下载与 ZIP 条目、运行历史持久化、全选、刷新后设置保留、一键恢复默认、图片查看器翻页/缩放/键盘操作、390px 移动端无横向溢出、零外部网络请求和 `pageerror` 检查。

首次冒烟曾发现“运行历史”按钮放在结果工具栏中，刷新后结果区隐藏导致按钮不可点击；已将按钮移动到输出设置配置行作为常驻入口，并重新运行通过。

### 4.3 v1.10.0 既有能力回归

```bash
python3 "/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.11.0/regression-smoke_test.py"
```

最终结果：

```text
SMOKE_TEST_PASSED
```

回归覆盖导入预检、批量生成、失败负向用例、结果筛选搜索、快捷键帮助、移动端布局、协作式取消和页面脚本错误检查。

### 4.4 证据文件

- `upgrade-versions/versions/v1.11.0/smoke-output.txt`
- `upgrade-versions/versions/v1.11.0/regression-output.txt`
- `upgrade-versions/versions/v1.11.0/verification-report.md`
- `upgrade-versions/versions/v1.11.0/implementation-notes.md`

## 5. 保存路径

- 云端工作主文件：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 云端版本化 HTML：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool_v1.11.0.html`
- 根目录版本 README：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/readme-（v1.11.0）.md`
- 版本归档目录：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.11.0/`
- 版本快照：`upgrade-versions/versions/v1.11.0/code-snapshot.tar.gz`

## 6. 回滚方式

1. 用项目根目录 `pdf-watermark-tool_v1.10.0.html` 覆盖工作主文件 `pdf-watermark-tool.html`。
2. 或从 `upgrade-versions/versions/v1.10.0/code-snapshot.tar.gz` 恢复 v1.10.0。
3. 本地 Windows 备份目录 `F:\我的小程序\pdf-watermark-tool` 中保留 v1.10.0 副本，可直接打开。
4. v1.11.0 版本目录、版本化 HTML、README 和测试证据保留为审计记录，不删除。

## 7. 已知问题与遗留限制

- 浏览器下载到本地磁盘时若目标文件已存在，仍由浏览器决定重命名、覆盖或询问；网页无法绕过浏览器下载管理器。`overwrite` 仅保证本批次/ZIP 内同名条目去重。
- 运行历史仅保存在当前浏览器本地，不跨设备同步；清除浏览器站点数据会一并清除。
- 图片查看器缩放通过当前页图片宽度实现，适合离线兜底查看，不替代专业 PDF 阅读器。
- 网页版仍不提供 PDF 权限密码；水印烧录进像素，文字不可选、不可复制。
- 本次是第 3 次定时触发，不是第 7 次；“一周升级总结.md”按计划在第 7 次成功触发后生成。

## 8. 离线、安全与合规确认

本版本保持单文件 HTML、原生 JS、CSS/JS/图标内联、`file://` 双击可用、文件不上传、默认零外部网络依赖；未引入服务端、账号、付费 API、构建步骤或外部 CDN。未执行生产部署、强制推送、公开发布、支付、凭据修改或对外消息发送。一键恢复设置仅清理本工具已知本地偏好，不删除用户原始文件。

## 9. 本地 Windows 备份

- 目标环境：`MYREMOTEPC`（Windows，PowerShell 7.6.4）
- 目标目录：`F:\我的小程序\pdf-watermark-tool`
- HTML 备份：`F:\我的小程序\pdf-watermark-tool\pdf-watermark-tool_v1.11.0.html`
- HTML 字节数：3,228,774
- HTML SHA-256：`166370E507DCAF5089FC4960BA343C119DF38CE2A369117225641FCF32695254`
- 报告目录：`F:\我的小程序\pdf-watermark-tool\v1.11.0-reports\`
- 已校验报告：`verification-report.md`、`implementation-notes.md`、`smoke-output.txt`、`regression-output.txt`
- README 备份目标：`F:\我的小程序\pdf-watermark-tool\readme-（v1.11.0）.md`
- 备份状态：`success`。HTML 与报告已在 Windows 端通过 `Get-FileHash -Algorithm SHA256` 校验；README 随本定稿复制到同一目录，最终 README 哈希以 `upgrade-versions/run-log.json` 的 `local_backup` 记录为准。
- 本地备份是副本，不替代云端版本目录和 `code-snapshot.tar.gz`；回滚优先使用云端版本目录、版本化 HTML 或本地备份中的对应版本 HTML。
