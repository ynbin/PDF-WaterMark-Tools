# 验证报告：v1.5.0 基线归档

## 验证环境

- 时间：2026-11-29 21:26（Asia/Shanghai）
- 环境：云端 Linux VM
- 项目路径：`/home/user/Doubao/chats/38457240721665538/图片型PDF水印工具_离线版`

## 执行结果

| 命令/检查 | 结果 | 证据 |
|---|---|---|
| `sha256sum` 工作主文件与基线文件 | 通过 | 两者均为 `ebe8e6d694f72265bed7e7abccc38e7dfaabf452d00b771d447455e4a35d4bae` |
| Python 读取文件大小与文件头 | 通过 | `size=3774007`，`head=b'<!DOCTYPE html>'` |
| `version_store.py init` | 通过 | 已创建 `upgrade-versions/versions.json` 与 `upgrade-versions/versions/` |
| 浏览器 E2E | 未执行 | 本轮目标为基线固化；后续版本需执行实际验证 |

## 验收标准核对

- [x] 基线文件完整复制到主项目目录。
- [x] 工作主文件与不可变基线文件内容一致。
- [x] 版本仓库初始化成功。
- [x] 基线哈希与 README 记录一致。

## 未覆盖风险

- 未在本轮重新打开浏览器验证 PDF 转换、水印烧录、ZIP 下载和移动端 WebView 行为。
- 后续定时任务运行时应先检查项目文件、版本索引和可用验证工具，再决定当日实现与验证方式。
