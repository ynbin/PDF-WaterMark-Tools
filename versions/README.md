# 历史版本 / Historical Versions

本目录保留最近 5 个版本的可运行单文件应用，用于回滚与对照。更早的 v1.5.0–v1.23.0 不在本仓库内（其版本说明仍在 `docs/releases/`），需要时从原始归档目录取。

命名规则：`pdf-watermark-tool-vX.Y.Z.html`。当前版本在仓库根目录 `pdf-watermark-tool.html`。

## 回滚方式

```bash
cp versions/pdf-watermark-tool-v1.27.0.html pdf-watermark-tool.html
```

覆盖后刷新浏览器即生效。回滚不影响本地已保存的参数。

## 版本清单

| 版本 | 文件 | 大小（字节） | SHA-256 | 版本说明 |
|---|---|---|---|---|
| v1.24.0 | `pdf-watermark-tool-v1.24.0.html` | 3452077 | `47b79fb944efe554c92e3fa2f0dc4184aac79049f3b1fe4e701e3259e745f15a` | [v1.24.0](../docs/releases/v1.24.0.md) |
| v1.25.0 | `pdf-watermark-tool-v1.25.0.html` | 3464416 | `84a0547597ce3ff9c78da0ad14786bcea9a75e8cb0ddce400ea3491ccebdeacc` | [v1.25.0](../docs/releases/v1.25.0.md) |
| v1.26.0 | `pdf-watermark-tool-v1.26.0.html` | 3488263 | `c1a9cda355be67195ecc9512bb17b034d6ee23c92f2e5a65bd622126ab20ac9a` | [v1.26.0](../docs/releases/v1.26.0.md) |
| v1.27.0 | `pdf-watermark-tool-v1.27.0.html` | 3507479 | `cfd0b022c8c87b164a933f6b24fa04aabd122778436179aae6e0c336c3530487` | [v1.27.0](../docs/releases/v1.27.0.md) |
| v1.28.0 | `pdf-watermark-tool-v1.28.0.html` | 3514090 | `c5f1fdb2156d78e99c4b06c6b1322b9df3fec0a2ce0941973c66bec075c2bc3a` | [v1.28.0](../docs/releases/v1.28.0.md) |

## 说明

- 表中 SHA-256 为完整值，v1.28.0 与仓库根目录当前文件同哈希，可直接核对。
- v1.5.0–v1.23.0 已移出仓库以控制体积；各版过程档案仍完整保留在 `docs/history/versions/`（`v1.10.0` 精简前备份亦不在仓库内）。
- **哈希差异**：v1.25.0–v1.28.0 与当前文件在 2026-12-29 删除过 NAS 帮助面板中的一句话（中英各一处），因此 SHA-256 与各版 `docs/releases/` 记载的原始指纹不同，功能未变；v1.24.0 未被改动。
