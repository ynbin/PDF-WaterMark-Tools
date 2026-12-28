# v1.23.0 验证报告（verification-report）

- 版本：v1.23.0
- 验证时间：2026-12-07 23:06–23:35（Asia/Shanghai）
- 被测文件：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版/pdf-watermark-tool.html`
- 最终 SHA-256：`fbf2128731fe988536ebf20d0a91c80f8ebe94c7f10ee27e728fd1effa86d245`，3,428,838 B
- 基线 SHA-256：v1.22.0 `a9ec0f056e418d497817e0d2ea5e7ffe077381dcd33c82f81e5c2ba3bada11d6`（3,415,516 B）
- 结论：**通过（pass）**。专项 E2E 23/23，全量回归 smoke/edge/v116/v119/v120 全部通过，静态检查通过，无 pageerror、无外部网络请求。

## 1. 测试环境

- 云主机 vm（Linux），Node v22.23.4（`node --check`），Python 3.12.11。
- Playwright（Python）+ Chromium（`/usr/local/bin/chromium`，headless），启动参数 `executable_path='/usr/local/bin/chromium'`、`args=['--no-sandbox','--disable-dev-shm-usage']`。
- 辅助库：pypdf 5.9.0、pikepdf 10.5.1、reportlab 4.4.1（生成测试样本/解密校验）。
- 全部 E2E 以 `file://` 打开本地单文件，`accept_downloads=True`，不依赖网络与服务端。

## 2. 静态检查（真实命令与结果）

命令：

```bash
python3 /tmp/v123-build/static-check.py
```

结果（留存 `static-check-v123.txt`）：

- 提取内联 `<script>` 块 14 个，`node --check` **14/14 OK**（含 pdf.js/pdf-lib/SheetJS 等内联 vendor 与业务块）。
- HTMLParser 解析真实标签：`script=14、link=1、textarea=1、select=11、label=30、em=12`（select 由 v1.22 的 10 增至 11，新增 `#resultSort`）；真实 `src/href` 中 `http(s)://` 外链 **0**。
- 关键符号全部存在：v1.22 回归保护符号（`renderWmTextTemplate/withRenderedWmText/buildItemWmContext/buildPreviewWmContext/updateBeforeUnloadGuard/removeFileById/ERR_FIELD_MAP/aria-invalid/id="wmLayout"/opts.layout === 'center'/help.deleteFile/run.leaveGuard/wm.layoutTile/wm.layoutCenter/text.split(/\r\n|\r|\n/)/toggleAllVisibleFiles(true)`）+ v1.23 新增（`id="resultSort"/RESULT_SORT_STORAGE_KEY/loadResultSortPreference/state.resultSort/sort === 'nameAsc'/sort === 'failFirst/id="wmPlaceholderChips"/id="namePlaceholderChips"/insertAtCursor/result.selectAria/row.setAttribute('role', 'listitem')/id="resultList" class="result-list" role="list"/id="wmAnglePresets"/syncAnglePresetActive/data-angle/dedupeDuplicateSelection/queue.dedupeBtn/queue.dedupeDone`）。
- 版本号：`v1.23.0` 出现 5 处（4 处运行值 + CSS 注释 1 处），残留 `v1.22.0` 0 处；`#wmText` 为 textarea。
- 输出：`=== STATIC CHECK PASS ===`。

## 3. 专项 E2E（A/C/E/F/G 五项，23/23）

命令：

```bash
cd /tmp/v123-build && python3 e2e-v123-results-queue-wm-a11y.py
```

输出留存 `e2e-v123-output.txt`，末尾 `23/23 passed`，`SystemExit(0)`。

| 组 | 用例 | 结果 |
|---|---|---|
| V | 版本号 `#appVersion==v1.23.0`；无外部请求；无 pageerror | PASS |
| G | 点 `-45°` → `#wmAngle=-45` 且按钮 `is-active`/`aria-pressed=true`；点 `90°` → 值 90、90 高亮、-45 取消高亮 | 2/2 PASS |
| E | 水印 textarea 光标处点 `{date}` chip → `ABC{date}`；命名模板光标处点 `{index}` chip → `{original}.pdf{index}`；插入走 input 事件无 pageerror，用例后恢复默认模板 | 2/2 PASS |
| C | 结果行复选框 `aria-label` 含输出名（实测 `选择结果 zebra.pdf`）；`#resultList role=list`、`.result-row role=listitem`；`#resultSummary aria-live=polite` | 3/3 PASS |
| A | 默认 order 且 3 行；nameAsc 顺序 `[alpha,mango,zebra].pdf`；nameDesc 顺序 `[zebra,mango,alpha].pdf`；sizeDesc/durationDesc/failFirst 切换均保持 3 行无报错；reload 后 `#resultSort=nameDesc` 持久化 | 7/7 PASS |
| F | 上传字节相同的 dup-a/dup-b + other 共 3 行；初始勾选全 false；体检出现 1 组重复与 `#queueDedupeBtn`；点击后文件行数仍为 3（未删除），勾选为 dup-a=true、dup-b=false、other=true（全空态显式选择分支）；按钮在 renderQueueHealth 重建后仍存在 | 6/6 PASS |
| Z | 全程无 pageerror、无外部 http(s) 请求 | 2/2 PASS |

说明：

- A 排序在生成 3 个不同名 PDF（zebra/alpha/mango）后断言；nameAsc/nameDesc 为纯 ASCII 名称，顺序稳定；size/duration/failFirst 仅做切换冒烟（不依赖易受环境影响的字节/耗时绝对值）。
- F 用 `shutil.copyfile` 复制同一 reportlab 样本得到字节完全相同的 dup-a.pdf/dup-b.pdf（reportlab 每次保存含时间戳/ID，直接生成两份会因元数据不同而指纹不同，故采用字节复制）；点击去重前先显式清空勾选，确定性走“全空态”分支。
- 专项脚本与脱敏输出归档于版本目录根与 `evidence/`。

## 4. 全量回归（在 /tmp 副本适配，未修改 upgrade-versions 历史归档）

回归脚本复制自 `upgrade-versions/versions/v1.22.0/regression/` 到 `/tmp/v123-build/regression/`，仅在副本上：① smoke 版本断言 `v1.22.0→v1.23.0`；② v116/v119/v120 输出目录隔离到 `/tmp/v123-build/regression-out/`。加密模式均为脚本内显式选择（none/open-password/permissions/random），未改产品代码。

| 回归 | 命令 | 结果 | 输出 |
|---|---|---|---|
| 冒烟 | `python3 regression-smoke-v121.py` | `SMOKE_TEST_PASSED`（含协作式取消段） | `reg-smoke-output.txt` |
| 边界/负向 | `python3 e2e-v116-edge.py` | `total=4 passed=4 failed=0` | `reg-v116-edge-output.txt` |
| v1.16 主回归 | `python3 e2e-v116.py` | `total=34 passed=34 failed=0` | `reg-v116-output.txt` |
| v1.19 随机密码 | `python3 e2e-v119-random-owner.py` | `total=38 passed=38 failed=0` | `reg-v119-output.txt` |
| v1.20 权限重构 | `python3 e2e-v120-permissions-refactor.py` | `total=41 passed=41 failed=0` | `reg-v120-output.txt` |

合计 edge/v116/v119/v120 共 117 项断言 + smoke 全部通过，覆盖：不加密/open-password/AES-256 权限位、random 每文件随机所有者密码、权限矩阵、命名/冲突/ZIP、结果筛选与详情、取消段（smoke）、加密失败不回退明文、超长 UTF-8 密码拦截等。

### 4.1 测试夹具缺失与重建（非产品缺陷）

运行 edge/v116 前 `/tmp/pdf-encrypt-check/sample-text.pdf` 因 /tmp 跨天易失被清理（v119/v120 自带 `make_sample` 不受影响）。使用 reportlab 重建等价单页样本（1,487 B，仅用于上传与加密/解密，不校验正文）后 edge 4/4、v116 34/34 通过。此为测试环境夹具恢复，未改动产品代码。

## 5. 测试驱动的真实修复（不伪造通过）

1. **补丁事务拦截（G3 伪缺口）**：apply-v123.py 首次执行在 `html-summary-live` 组命中 0 次（`#resultSummary` 在 v1.22 已带 `aria-live="polite"`），脚本按“任一不符整体不写回”退出，主文件 SHA 未变；删除该冗余组后 34 组全部应用成功。
2. **A 持久化测试等待修正（测试侧）**：专项 E2E 首轮 18/20，reload 后结果工具栏随结果区隐藏，`wait_for_selector('#resultSort')` 默认等 visible 超时；改为 `wait_for_function` 等待元素 attached 且 6 个 option 就绪后读取 value，持久化断言通过（产品启动回填逻辑本身正确）。
3. **F 去重按钮漏设 id（产品缺陷，已修复）**：首轮 F 用例等待 `#queueDedupeBtn` 超时；诊断脚本（`diag-f.py`/`diag-f-output.txt`）显示体检已成功检出重复组且按钮文案已在 DOM，但按钮创建时漏写 `dedupeBtn.id='queueDedupeBtn'`，导致 id 选择器找不到。在主文件 `renderQueueHealth` 按钮创建处补 `dedupeBtn.id = 'queueDedupeBtn'` 后，专项 23/23 通过。该修复为纯前端一行，静态检查与全部回归复跑通过。

## 6. 安全与隐私核对

- 本版本未改动 AES-256/权限位/随机 owner 密码底层实现；E2E 显式 none 模式，未产生真实随机密码；含明文密码的临时产物仅落 `/tmp/v123-build/`，不归档进版本目录（regression-out 下载产物不纳入归档）。
- F 去重只调整 `state.selectedFiles` 勾选状态，**不删除/移动/重命名任何文件**（E2E 断言点击后 `#fileList .file-item` 仍为 3）。
- 未删除用户原始文件，未执行 git push、生产/公开发布、支付、凭据修改或对外消息发送。
- 全部产物位于项目目录与 `/tmp/v123-build/`；版本归档不含 Cookie/token/密码。
- 离线约束：零外部网络请求（专项 Z-no-external-request 与静态外链检查均为 0），文件不上传。

## 7. 遗留与未覆盖项（如实记录）

- **B 协作式取消确定性 pending 慢夹具 E2E 继续顺延至 v1.24**：v1.22 顺延的配套测试债。本轮 smoke 取消段（`regression-smoke-v121.py` 第 205–232 行）已用 `fileToCanvases` 1200ms 延迟慢夹具在处理中点击停止，断言 `#cancelRunBtn` 隐藏、`#statusText` 含“已停止”、至少 1 个成功下载链接、`.result-fail` 为 0、无 pageerror，本轮真实 PASS；独立可控 pending Promise 夹具的增量主要是精确时序，边际价值有限且存在 pending 释放/悬挂稳定性风险，故不强行新增，顺延 v1.24 评估。
- 体检重复项在文件行的 warning 文案带“解析失败：”前缀（v1.15 既有渲染：重复提示被并入 `row.warning` 后统一加 `queue.warning` 前缀），措辞对“内容重复提示”略有误导；非本次引入，列入后续候选（体检预警定位/文案优化，对应落选候选 I）。
- 未做每文件独立水印（M）、统一纸张 A4/Letter（H）、运行历史摘要复制（M）、配置导入原子化（D）、ZIP 条目排序（Q）、移动触控增强（N）、水印字符计数（K）；详见 upgrade-plan.md 评分表。
- 新增 localStorage 键 `wb-image-pdf-result-sort-v1` 为纯展示偏好，旧版本忽略该键，无数据迁移；回滚无需清理。
- 既有边界延续：图片型 PDF 文字不可选；浏览器端 pdf-lib 权限密码静默忽略（UI 已说明）。

## 8. 回滚验证

- 回滚基线 `pdf-watermark-tool_v1.22.0.html`（SHA `a9ec0f056e418d497817e0d2ea5e7ffe077381dcd33c82f81e5c2ba3bada11d6`）可直接覆盖主文件；v1.23.0 版本目录与 `code-snapshot.tar.gz` 归档不可变。
- 本次补丁为纯前端单文件改动，无数据库/服务端迁移，回滚无需额外清理。
