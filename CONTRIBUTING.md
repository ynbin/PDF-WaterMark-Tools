# 贡献指南 / Contributing

这是一个个人维护的单文件离线工具，欢迎以 Issue 和 Pull Request 的形式提出问题与改进。

## 提交问题

- 功能缺陷请用 **Bug report** 模板，写明版本（如 v1.28.0）、操作系统与浏览器版本、复现步骤、期望与实际结果。
- 功能建议请用 **Feature request** 模板，说明使用场景与收益，而不是只给结论。
- 涉及安全的问题不要公开提 Issue，见 [SECURITY.md](SECURITY.md)。

## 提交代码

1. 从 `main` 拉分支，分支名用 `fix/` 或 `feat/` 前缀加简短描述。
2. 改动集中在 `pdf-watermark-tool.html` 单个文件内；不要引入外部脚本、外部样式或网络请求，这是项目的硬约束。
3. 新增界面文案必须同时补齐中英两套词典键，键名成对出现。
4. 提交前本地跑一遍静态检查：

   ```bash
   python3 tests/static-check.py
   ```

   要求输出 `STATIC CHECK PASS`；若改动涉及核心生成链路，再跑 `tests/e2e/` 下的专项脚本。

5. 提交信息采用 `类型: 摘要` 的形式，类型用 `feat`、`fix`、`docs`、`test`、`refactor`、`chore` 之一。示例：`feat: 结果详情支持一键复制 SHA-256`。

## 版本与发布约定

- 版本号采用语义化版本，历史节奏为每版递增 `PATCH`（v1.5.0 → v1.28.0）。
- 每个版本需同时产出四样东西，缺一不算完成：
  1. 更新后的 `pdf-watermark-tool.html`；
  2. 归档副本 `versions/pdf-watermark-tool-vX.Y.Z.html`；
  3. 版本说明 `docs/releases/vX.Y.Z.md`；
  4. 本仓库 `CHANGELOG.md` 增加对应条目，并在 `docs/history/versions/vX.Y.Z/` 留下方案、实施记录与验证报告。
- 验证口径：静态检查必须 PASS；专项 E2E 全过；回归脚本零 `[FAIL]`。未跑通不得宣称通过。
- 回滚保障：新版本不得覆盖历史版本文件，回滚靠复制对应版本文件实现。

## 文档与目录

- 用户向文档放 `README.md` 与 `docs/usage.md`；过程性记录放 `docs/history/`，不要混进根目录。
- 新增目录或调整结构时，同步更新 `README.md` 的「仓库结构」一节。

## 许可

提交的代码默认按本仓库的[内部专有许可](LICENSE)授权：版权归本仓库所有，不对外分发，也不随提交转移任何对外授权。
