# readme-（v1.14.0）

- 版本号：v1.14.0
- 触发日期：2026-12-04（Asia/Shanghai）
- 触发性质：第 6 次定时触发（计划共 7 次；本次不是第 7 次，不生成一周升级总结）
- 基线版本：v1.13.0
- 版本主题：历史统计、进度 ETA、ZIP 扁平化、拖拽排序与勾选生成
- 最终 HTML：`pdf-watermark-tool_v1.14.0.html`
- 工作主文件：`pdf-watermark-tool.html`（已更新为 v1.14.0）
- 版本目录：`upgrade-versions/versions/v1.14.0/`

## 1. 候选发散与最终入选方案

本次共提出 **11 个互不重复候选创意/功能方向**，覆盖实用功能、体验/创意效率、健壮性、可测试性和可维护性。统一评分权重为：用户价值 25、可行性 20、回归风险 15、维护成本 10、可测试性 10、安全合规 10、回滚难度 5、工作量收益 5；风险、成本和难度类按越低越好计分。

| 排名 | 方案 | 总分 | 入选理由 |
|---:|---|---:|---|
| 1 | 本地运行历史统计仪表盘 | 93 | 复用已有本地历史摘要，不增加网络或文件内容读取；可直接提升批量运行复盘效率，回归风险低。 |
| 2 | 批量进度 ETA 与处理速率 | 88 | 长批次处理时反馈价值高；仅做本地估算，不改变转换引擎和调度逻辑。 |
| 3 | ZIP 扁平化目录选项 | 87 | 满足部分用户直接下载扁平 ZIP 的需求；默认关闭，保留既有目录结构行为，兼容旧习惯。 |
| 4 | 文件队列拖拽排序 | 86 | 与既有上移/下移按钮互补，适合桌面端快速整理队列；限定默认视图和非运行状态，避免与排序/运行状态冲突。 |
| 5 | 输入队列勾选与仅处理选中文件 | 85 | 解决“只处理部分导入文件”的高频需求；无勾选时保持处理全部文件的旧行为，兼容性好。 |

顺延候选：ZIP 输出清单 manifest（81）、队列键盘排序快捷键（84）、失败自动重试与指数退避（79）、重复文件内容指纹检测（75）、图片水印/Logo 叠加（74）、PDF 页码范围选择（70）。

## 2. 关键功能与改动

1. **本地运行历史统计仪表盘**
   - 在历史面板新增统计区，汇总运行次数、文件数、成功/失败/跳过、成功率、输出体积、总耗时、平均耗时和最近运行时间。
   - 统计仅读取最多 20 条本地运行摘要，不保存文件内容或 Blob URL。

2. **批量进度 ETA 与处理速率**
   - 运行中根据已用时间、完成数和总数估算剩余时间与每分钟处理数。
   - 完成、取消、清空、新一轮开始或重试开始时清空或重置 ETA，避免过期估算。
   - ETA 仅为本地估算，不参与取消、重试或文件处理顺序。

3. **ZIP 扁平化目录选项**
   - 输出区新增“ZIP 扁平化目录”复选框，默认关闭。
   - 开启后 ZIP 条目只保留文件名，重名条目自动追加 `(2)`、`(3)`。
   - 全部 ZIP 与选中 ZIP 统一使用条目构建逻辑；设置纳入本地配置和 JSON 导入/导出。

4. **文件队列拖拽排序**
   - 支持桌面端 HTML5 拖拽排序，并保留原有上移/下移按钮。
   - 仅在非运行、无搜索词且默认排序时启用，避免与搜索排序和批量运行状态冲突。
   - 拖拽后同步刷新文件列表、命名预览和首文件预览。

5. **输入队列勾选与仅处理选中文件**
   - 文件队列新增单行勾选和工具栏全选框，支持当前可见文件全选/取消全选和半选状态。
   - 存在勾选项时只生成勾选文件；无勾选时保持处理全部文件的旧行为。
   - 勾选状态仅保存在当前页面会话，不写入 localStorage；刷新后需重新勾选。
   - 命名预览、首文件预览、生成进度和运行历史统计均按当前待处理队列计算。

6. **文档与归档**
   - 更新根目录 `README.md`、`upgrade-versions/CHANGELOG.md`、`INDEX.md`、`run-log.json` 和 `schedule-plan.json`。
   - 版本目录归档升级方案、实施记录、验证报告、测试脚本、测试输出、manifest、版本 README 和源码快照。

## 3. 验证命令与真实结果

### 3.1 静态检查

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

结果：13 个内联 script 块全部通过 `node --check`；外部 script src 0、外部非 data link 0、外部 CSS `url()` 0；`STATIC_CHECK_PASSED`。

### 3.2 v1.14.0 专项浏览器冒烟

```bash
python3 upgrade-versions/versions/v1.14.0/smoke_test.py
```

结果：`SMOKE_TEST_PASSED`。

覆盖历史统计、ETA、全部 ZIP 扁平化、选中 ZIP 扁平化、拖拽排序、全选/取消全选、勾选文件生成、移动端无横向溢出、pageerror 和外部请求检查。

### 3.3 v1.13.0 回归冒烟

```bash
python3 upgrade-versions/versions/v1.14.0/regression-smoke_test.py
```

结果：`SMOKE_TEST_PASSED`。

回归脚本由 v1.13.0 复制并更新版本断言，覆盖中英文切换、导入预检、PNG 生成、失败重试、结果筛选、移动端、协作式停止和既有主要流程。

测试过程中修正的是测试脚本问题：历史统计初始化脚本改为立即执行函数；ZIP 扁平化断言按真实 `{original}.pdf` 命名规则修正；重载后重新导入文件以符合 File 对象不跨刷新持久化的浏览器行为。产品 HTML 在静态检查后未再修改。

## 4. 文件路径与 SHA-256

- 云端工作主文件：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 云端版本化 HTML：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool_v1.14.0.html`
- 版本 README 根目录入口：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/readme-（v1.14.0）.md`
- 版本 README 归档副本：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.14.0/readme-（v1.14.0）.md`
- 版本目录：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/upgrade-versions/versions/v1.14.0/`
- 最终 HTML 大小：3,291,852 bytes
- 最终 HTML SHA-256：`cf9d6fef6bc0e0c466707211a2c891570827913a7fad586c67010566af2c3edd`

## 5. 本地 Windows 备份

云端归档完成后已切换到本地 Windows 环境 `MYREMOTEPC`，目标目录固定为：

`F:\我的小程序\pdf-watermark-tool`

本次备份状态：**success**。

- 备份时间：2026-12-04T23:24:56+08:00 至 2026-12-04T23:26:09+08:00（Asia/Shanghai）
- 下载方式：`Invoke-WebRequest`
- 校验方式：`Get-FileHash -Algorithm SHA256`
- HTML 与云端 `sha256sum` 结果一致。

| 本地路径 | 字节数 | SHA-256 |
|---|---:|---|
| `F:\我的小程序\pdf-watermark-tool\pdf-watermark-tool_v1.14.0.html` | 3,291,852 | `CF9D6FEF6BC0E0C466707211A2C891570827913A7FAD586C67010566AF2C3EDD` |
| `F:\我的小程序\pdf-watermark-tool\v1.14.0-reports\verification-report.md` | 5,876 | `7F4038383AF10DBB7327366C7FC75B3F3FEFB83CC69460E27E66550818126662` |
| `F:\我的小程序\pdf-watermark-tool\v1.14.0-reports\implementation-notes.md` | 8,324 | `6D16204FA932F8B63836666D0DB80CEEC0B76CF42C053C92B9B9B3D04A116273` |
| `F:\我的小程序\pdf-watermark-tool\v1.14.0-reports\smoke-output.txt` | 18 | `E69FD31251079D01F18CC667C3A127CDB2DFB4D54DF084943C9D6EF29ABC77A0` |
| `F:\我的小程序\pdf-watermark-tool\v1.14.0-reports\regression-output.txt` | 18 | `E69FD31251079D01F18CC667C3A127CDB2DFB4D54DF084943C9D6EF29ABC77A0` |
| `F:\我的小程序\pdf-watermark-tool\v1.14.0-reports\static-check-output.txt` | 465 | `625091CDEEFAACF3EA91D8A7E2DE0C39F091D96AD3D51422931E804486F46B93` |

版本 README 随后单独上传并下载到 `F:\我的小程序\pdf-watermark-tool\readme-（v1.14.0）.md`，下载后同样使用 `Get-FileHash` 校验。

## 6. 回滚方式

1. 推荐直接使用云端版本化文件：`pdf-watermark-tool_v1.13.0.html`。
2. 将其复制覆盖工作主文件 `pdf-watermark-tool.html`，即可回到 v1.13.0；v1.14.0 版本化 HTML 会保留，不被删除。
3. 也可从 `upgrade-versions/versions/v1.14.0/code-snapshot.tar.gz` 或本地 Windows 备份目录恢复对应版本。
4. 回滚不涉及删除用户原始文件、历史版本目录或 F 盘备份；仅替换工作主文件即可。

## 7. 已知问题与遗留限制

- 失败自动重试与指数退避、重复文件内容指纹检测、ZIP manifest、队列键盘排序、图片 Logo 水印和 PDF 页码范围已评分顺延。
- 运行历史仅保存在当前浏览器 localStorage，最多 20 条，不跨设备同步；清除站点数据会删除。
- 文件勾选状态仅在当前页面会话有效，刷新后需重新勾选。
- ZIP 扁平化只改变归档内条目路径，不修改源文件；浏览器下载到磁盘时的重名仍由浏览器下载策略处理。
- ETA 受文件大小、PDF 页数、浏览器渲染和设备性能影响，仅为本地估算。
- 网页版不提供 PDF 权限密码；水印仍烧进像素，文字不可选、不可复制。
- 本次未在真实 Windows/macOS/Android 浏览器手工点击验证；云端使用 Chromium 无头浏览器覆盖主要 DOM、下载、事件和离线行为。

## 8. 离线单文件与文件不上传约束确认

- 最终产物仍为单个 HTML 文件，原生 JS、CSS、图标和依赖均内联。
- 支持 `file://` 双击打开，默认零外部网络依赖；静态检查确认外部 script、外部非 data link 和外部 CSS `url()` 均为 0。
- 未引入服务端、账号、付费 API、构建步骤或外部 CDN。
- 未执行文件上传、git push、生产发布、公开发布、支付、凭据修改或对外消息发送。
- 未删除用户原始 v1.5 基线、历史版本目录或用户文件。
