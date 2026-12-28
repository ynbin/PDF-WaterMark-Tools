# 验证报告：v1.24.0

- 版本：v1.24.0（第二周期第 3 次定时触发，cycle-local=3，全局 trigger_number=10）
- 触发日期：2026-12-08（Asia/Shanghai）23:00 窗口，23:28 启动。
- 基线：v1.23.0（SHA-256 `fbf2128731fe988536ebf20d0a91c80f8ebe94c7f10ee27e728fd1effa86d245`，3,428,838 字节）。
- 最终 HTML：`pdf-watermark-tool.html` / `pdf-watermark-tool_v1.24.0.html`，SHA-256 `47b79fb944efe554c92e3fa2f0dc4184aac79049f3b1fe4e701e3259e745f15a`，3,452,077 字节。
- **结论：PASS（静态检查 + 专项 E2E 32/32 + 全量回归全部通过）。**

## 一、测试环境

- Node.js v22.23.4（`node --check` 语法检查）
- Python 3.12.11（静态检查、E2E 驱动、zipfile/pypdf/pikepdf/reportlab 校验）
- Playwright + Chromium（`/usr/local/bin/chromium`，headless，`--no-sandbox --disable-dev-shm-usage`，`executable_path` 显式指定），`file://` 直接打开本地单文件 HTML
- 测试夹具：reportlab 生成的 3 页 PDF、同字节重复 PDF（dup-a/dup-b）、不同内容 PDF、ZIP 下载产物；加密夹具 `/tmp/pdf-encrypt-check/sample-text.pdf` 跨天被清理后已用 reportlab 重建等价单页样本（仅测试环境恢复，非产品改动）。

## 二、静态检查

- 命令（项目根目录）：`python3 upgrade-versions/versions/v1.24.0/static-check.py`
- 证据：`static-check-output.txt`
- 真实结果：
  - `inline script blocks: 14`，14 个内联 `<script>` 块全部 `node --check` 通过；
  - 标签计数 `{'script': 14, 'link': 1, 'textarea': 1, 'select': 12, 'label': 37, 'em': 13, 'details': 1}`；`external http(s) refs in real tags: 0`（唯一 `link` 为内联 data URI 图标，非外部资源）；
  - `symbol check done: 68 symbols`，v1.24 新增/依赖关键符号齐全；
  - `v1.24.0 occurrences: 9; residual v1.23.0: 1; residual v1.22.0: 0`（残留 1 处为刻意保留的 CSS 历史注释）；
  - `details metadata present: True`、`zipEntrySort select present: True`；
  - `=== STATIC CHECK PASS ===`。

## 三、专项 E2E（输出/队列/异常/排序）

- 命令（项目根目录）：`python3 upgrade-versions/versions/v1.24.0/e2e-v124-output-queue-guard.py`
- 证据：`e2e-v124-output.txt`（脚本实时打印与 SUMMARY 各一遍，故文件内 `[PASS]` 行计数为 64，实际用例 32；`[FAIL]` 0）。
- 最终结果：**32/32 passed**，无 pageerror、无真实外部请求。

| 组 | 覆盖点 | 结果 |
|---|---|---|
| V 版本/离线 | `#appVersion==v1.24.0`、零外部 http(s) 请求、无 pageerror | 3/3 PASS |
| P 页面范围 | `1-2` 输出 2 页；非法 `abc` 被 validate 拦截且生成按钮禁用；越界 `99` 运行时友好失败（`.result-fail` 含“超出”）且无成功行、不冒充成功；留空输出全部 3 页 | 6/6 PASS |
| M 输出元数据 | 默认勾选清理 Producer；title/author/subject 写入一致；keywords 拆数组写入为 `k1 k2`；producer 清空为 `''`（不含 pdf-lib） | 6/6 PASS |
| I 体检定位 | 3 个可定位文件行；重复项 meta 无“解析失败”错误前缀且含“内容重复”；点击体检行与 `#queueLocateDupBtn` 均触发 `queue-locate-flash`；点击后文件数仍为 3（不删除） | 5/5 PASS |
| U 全局异常 | 守卫初始 hidden；`error` 事件显示友好文案；复制诊断含 `v1.24.0` 与错误 message；关闭后隐藏；`unhandledrejection` 同样被捕获 | 5/5 PASS |
| Z ZIP 排序 | nameAsc 条目顺序 alpha/mango/zebra 且 manifest 固定末尾、含 `zipEntrySort=nameAsc`；nameDesc 反向；order 保持生成顺序且 manifest 末尾、字段值为 order | 7/7 PASS |

### 失败与修复过程（真实记录，未伪造通过）

1. 初版专项 27 项中 25 通过，2 个 FAIL 均为**测试脚本缺陷**：
   - M 组 `#metaTitle` 位于未展开 `<details>` 内，Playwright `fill` 超时 → 测试先 `page.click('.metadata-details > summary')` 展开后再填；
   - U 组合成 `PromiseRejectionEvent` 缺少必需的 `promise` 成员 → 补 `promise: Promise.resolve()`。
2. 修复测试脚本并补齐断言后为 32 项中 30 通过，剩余 `M-keywords`、`M-producer-cleared` 2 个 FAIL，定位为**产品代码 G05b 缺陷**：内联 pdf-lib 的 `setKeywords` 期望数组并内部 `join(" ")`，原实现传字符串抛错；且 keywords 与 `setProducer('')` 同处一个 try，异常跳过 Producer 清理。修复为 keywords 拆数组、各字段独立 try/catch、`setProducer('')` 独立 try（详见 implementation-notes.md 第四节）。
3. 从 v1.23.0 干净备份重跑 38 组事务补丁、静态检查 PASS 后，重跑专项 E2E 达到 **32/32**。

## 四、全量回归（/tmp 副本适配，未改历史归档）

- 适配方式：将 v1.23 归档的 5 个回归脚本复制到 `/tmp/v124-regression/`，仅把 smoke 的版本断言 `v1.23.0 → v1.24.0`、把 OUT 输出目录由 `/tmp/v123-build/regression-out` 隔离到 `/tmp/v124-regression/out`；HTML 路径仍指向项目主文件（绝对路径）。**未修改 `upgrade-versions/versions/v1.23.0/` 等历史归档。**
- 证据：`regression/regression-smoke-v121-output.txt`、`regression/e2e-v116-edge-output.txt`、`regression/e2e-v116-output.txt`、`regression/e2e-v119-random-owner-output.txt`、`regression/e2e-v120-permissions-refactor-output.txt`。

| 回归脚本 | 覆盖范围 | 真实结果 |
|---|---|---|
| regression-smoke-v121.py | 导入/生成/筛选/键盘/移动/协作式取消等主流程（含 1200ms 慢夹具取消段） | `SMOKE_TEST_PASSED`（退出码 0） |
| e2e-v116-edge.py | 超长 UTF-8 密码拦截、加密失败不回退明文、失败状态展示、无 pageerror | `total=4 passed=4 failed=0` |
| e2e-v116.py | 默认回归、AES-256 打开密码、权限声明、校验、指纹、CSV、ZIP、预览拦截 | `total=34 passed=34 failed=0` |
| e2e-v119-random-owner.py | random 模式“打开/打印免密 + 随机所有者密码限制编辑”、CSV 表头/数据、权限位 | `total=38 passed=38 failed=0` |
| e2e-v120-permissions-refactor.py | 加密选项收敛、permissions 详情文案、`/P` 位矩阵、无权限/有权限分支 | `total=41 passed=41 failed=0` |

- edge/v116/v119/v120 合计 **117 项断言全部通过**，smoke 全部通过；v1.16/v1.19/v1.20 加密底层在本版本改动后无回归。
- 加密夹具 `/tmp/pdf-encrypt-check/sample-text.pdf` 跨天被清理，已用 reportlab 重建等价单页样本后 edge/v116 通过；属测试环境恢复，非产品缺陷。

## 五、离线、安全与隐私核查

- 单文件 HTML、原生 JS，CSS/JS/图标均内联；`file://` 双击可用；静态检查真实标签外部 http(s) 引用为 0，E2E 全程无外部请求。
- 文件不上传：所有处理在浏览器本地完成；新增元数据/页范围/ZIP 排序偏好仅存本机 localStorage。
- I 定位只做滚动/高亮/聚焦，E2E 断言点击后文件行数不变（不删除/移动/重命名）。
- U 诊断文本经断言含版本与错误 message，且不读取 `randomPwStore`、不含文件内容/密码/Cookie/token；本版 E2E 显式 none 加密，未产生真实随机密码，测试输出无密码明文。
- 未改动 AES-256/权限位/随机 owner 密码底层；未执行 git push、生产发布、删除用户数据、支付、凭据修改或对外发送。

## 六、复现命令清单（项目根目录）

```bash
# 1) 静态检查
python3 upgrade-versions/versions/v1.24.0/static-check.py
# 2) 专项 E2E（Playwright + Chromium，file://）
python3 upgrade-versions/versions/v1.24.0/e2e-v124-output-queue-guard.py
# 3) 全量回归（脚本为 /tmp 适配副本，历史归档未改）
python3 /tmp/v124-regression/regression-smoke-v121.py
python3 /tmp/v124-regression/e2e-v116-edge.py
python3 /tmp/v124-regression/e2e-v116.py
python3 /tmp/v124-regression/e2e-v119-random-owner.py
python3 /tmp/v124-regression/e2e-v120-permissions-refactor.py
```

## 七、已知限制与遗留

- B 协作式取消确定性 pending 慢夹具 E2E 继续顺延 v1.25（本轮由 smoke 取消段覆盖）。
- 每文件独立水印、统一纸张 A4/Letter 与水印坐标百分比自适应、ZIP 加密、系统主题跟随等未在本版实施（见 upgrade-plan.md 第 1.3 节）。
- 输出 PDF 元数据为全新栅格化文档的可选字段，不继承/清理源 PDF 元数据；Producer 清理依赖 pdf-lib `setProducer('')`，E2E 已用 pypdf 断言为空。
- 本地 Windows F 盘备份结果以 `run-log.json` 的 `local_backup` 字段为准（云端归档完成后执行）。
