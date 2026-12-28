# v1.22.0 验证报告（verification-report）

- 版本：v1.22.0
- 验证时间：2026-12-06 23:06–23:40（Asia/Shanghai）
- 被测文件：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 最终 SHA-256：`a9ec0f056e418d497817e0d2ea5e7ffe077381dcd33c82f81e5c2ba3bada11d6`，3,415,516 B
- 结论：**通过（pass）**。专项 E2E 23/23，全量回归 smoke/edge/v116/v119/v120 全部通过，静态检查通过，无 pageerror、无外部网络请求。

## 1. 测试环境

- 云主机 vm（Linux），Node v22.23.4（`node --check`），Python 3.12.11。
- Playwright（Python）+ Chromium 146.0.7680.31，启动参数 `executable_path='/usr/local/bin/chromium'`、`headless=True`、`args=['--no-sandbox','--disable-dev-shm-usage']`。
- 辅助库：pypdf 5.9.0、pikepdf 10.5.1、reportlab 4.4.1（生成测试样本/解密校验）。
- 全部 E2E 以 `file://` 打开本地单文件，`accept_downloads=True`，不依赖网络与服务端。

## 2. 静态检查（真实命令与结果）

命令：

```bash
python3 /tmp/v122-build/static-check.py
```

结果（留存 `static-check-v122.txt`）：

- 提取内联 `<script>` 块 14 个，`node --check` **14/14 OK**（含 pdf.js/pdf-lib/SheetJS 等内联 vendor 与业务块）。
- HTMLParser 解析真实标签：`script=14、link=1、textarea=1、select=10、label=30、em=12`；真实 `src/href` 中 `http(s)://` 外链 **0**（库注释里的示例 `<script src=...>` 非真实标签，不计入）。
- 关键符号全部存在：`renderWmTextTemplate/withRenderedWmText/buildItemWmContext/buildPreviewWmContext/updateBeforeUnloadGuard/removeFileById/ERR_FIELD_MAP/aria-invalid/id="wmLayout"/opts.layout === 'center'/help.deleteFile/run.leaveGuard/wm.layoutTile/wm.layoutCenter/text.split(/\r\n|\r|\n/)/toggleAllVisibleFiles(true)`。
- 版本号：`v1.22.0` 出现 4 处，残留 `v1.21.0` 0 处；`#wmText` 为 textarea。
- 输出：`=== STATIC CHECK PASS ===`。

## 3. 专项 E2E（G/K/O/R/S 五项，23/23）

命令：

```bash
cd /tmp/v122-build && python3 e2e-v122-watermark-guard-a11y-keys.py
```

输出留存 `e2e-v122-output.txt`，末尾 `V122_SUMMARY 23/23`，`SystemExit(0)`。

| 组 | 用例 | 结果 |
|---|---|---|
| V | 版本号 `#appVersion==v1.22.0`；无外部请求；无 pageerror | PASS |
| G | 首次加载 `#wmLayout=tile`；切 center 后 hook 捕获生成调用 `opts.layout=center`；生成 PDF 非空（49,339 B）；reload 后持久化 center；切回 tile | 5/5 PASS |
| K | 多行 textarea；`{date}` 替换为当日 YYYY-MM-DD；`{original}`→`sample`；`{name}`→`sample.pdf`；换行保留；未知 `{unknownX}` 原样保留；生成 PDF 非空（220,581 B） | 6/6 PASS |
| R | 清空水印文字 → `#wmText[aria-invalid=true]` 且 `aria-describedby=err-text`；恢复后移除；清空 PDF 命名模板 → `#pdfNameTemplate[aria-invalid=true]` 且 `aria-describedby=err-pdfNameTemplate`；恢复后移除 | 5/5 PASS |
| S | 上传 2 文件 → 2 行；聚焦首行按 Delete → 剩 1 行；聚焦剩余行 Ctrl/⌘+A → 可见文件复选框全 checked | 3/3 PASS |
| O | patch `Converter.fileToCanvases` 为 pending 制造运行窗口 → `window.onbeforeunload` 挂载；释放全部 pending（空画布走失败收尾）→ `window.onbeforeunload===null` | 2/2 PASS |

说明：

- G/K 生成均显式选择 `#pdfSecurityMode=none`，避免 v1.21 起默认 random 加密干扰水印断言；E2E 不打印、不归档任何真实随机所有者密码。
- O 用例只断言 `onbeforeunload` 挂载/卸载（headless 不依赖原生确认对话框文案）；运行中 Delete 保护由 `if (state.running) return` 代码守卫与静态检查覆盖（运行时文件行 `tabindex=-1` 不可聚焦，故未做 DOM 按键断言）。
- 专项脚本与脱敏输出归档于版本目录 `evidence/` 与版本目录根。

## 4. 全量回归（在 /tmp 副本适配，未修改 upgrade-versions 历史归档）

回归脚本复制自 `upgrade-versions/versions/v1.21.0/regression/` 到 `/tmp/v122-build/regression/`，仅在副本上：① smoke 版本断言 `v1.21.0→v1.22.0`；② 输出目录隔离到 `/tmp/v122-build/regression-out/`。加密模式均为脚本内显式选择（none/open-password/permissions/random），无需额外改动。

| 回归 | 命令 | 结果 | 输出 |
|---|---|---|---|
| 冒烟 | `python3 regression-smoke-v121.py` | `SMOKE_TEST_PASSED` | `reg-smoke-output.txt` |
| 边界/负向 | `python3 e2e-v116-edge.py` | `total=4 passed=4 failed=0` | `reg-edge-output.txt` |
| v1.16 主回归 | `python3 e2e-v116.py` | `total=34 passed=34 failed=0` | `reg-v116-output.txt` |
| v1.19 随机密码 | `python3 e2e-v119-random-owner.py` | `total=38 passed=38 failed=0` | `reg-v119-output.txt` |
| v1.20 权限重构 | `python3 e2e-v120-permissions-refactor.py` | `total=41 passed=41 failed=0` | `reg-v120-output.txt` |

合计 118 项回归断言 + smoke 全部通过，覆盖：不加密/open-password/AES-256 权限位、random 每文件随机所有者密码、权限矩阵、命名/冲突/ZIP、结果筛选与详情、取消段（smoke）、加密失败不回退明文、超长 UTF-8 密码拦截等。

### 4.1 测试夹具缺失与重建（非产品缺陷）

首次运行 edge/v116 时 Python 侧报 `FileNotFoundError: /tmp/pdf-encrypt-check/sample-text.pdf`：该夹具为 v1.16 时期生成于易失 `/tmp`，跨天已被清理（v1.19/v1.20 自带 `make_sample` 不受影响）。使用 reportlab 重建等价单页样本 `/tmp/pdf-encrypt-check/sample-text.pdf`（1,511 B，仅用于上传与加密/解密，不校验正文）后，edge 4/4、v116 34/34 通过。此为测试环境夹具恢复，未改动产品代码。

## 5. 安全与隐私核对

- 本版本未改动 AES-256/权限位/随机 owner 密码底层实现；E2E 显式 none 模式，未产生真实随机密码；含明文密码的临时产物仅落 `/tmp/v122-build/`，不归档进版本目录。
- 未删除用户原始文件，未执行 git push、生产/公开发布、支付、凭据修改或对外消息发送。
- 全部产物位于项目目录与 `/tmp/v122-build/`；版本归档不含 Cookie/token/密码。
- 离线约束：零外部网络请求（专项 V-no-external-request 与静态外链检查均为 0），文件不上传。

## 6. 遗留与未覆盖项（如实记录）

- B 协作式取消确定性慢夹具 E2E 顺延至 v1.23（评分未进前 5 的配套测试债）；当前由 smoke 取消段与 v1.20/v1.21 既有取消覆盖兜底。
- 未做每文件独立水印（M）、统一纸张 A4/Letter（H）、复制结果摘要（P）、队列体检增量（E 已具备页数/体积/重复指纹）。
- `center` 布局为页面中央单条，暂不支持每页多位置/自定义坐标；占位符仅白名单 5 个。
- 浏览器端图片型 PDF 文字不可选、pdf-lib 权限密码静默忽略的既有边界延续（UI 已说明）。

## 7. 回滚验证

- 回滚基线 `pdf-watermark-tool_v1.21.0.html`（SHA `9c30a5aa…`）可直接覆盖主文件；v1.22.0 版本目录与 `code-snapshot.tar.gz` 归档不可变。
- 本次补丁为纯前端单文件改动，无数据库/服务端迁移，回滚无需额外清理。
