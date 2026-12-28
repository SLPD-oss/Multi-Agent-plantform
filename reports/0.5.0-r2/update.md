# Agent Lab 0.5.0-r2 更新报告

本次仅整理 GitHub 仓库。桌面版仍为 v0.5.0，原安装包、实验库、模型和运行方式均不变。此次提交不触发桌面发布。

- [首页](../../README.md)保留平台下载、场景预览和常用入口。[文档目录](../../docs/README.md)列出设计资料和各代码目录用途。
- 原首页的详细步骤分别放入[使用指南](../../docs/guides/usage.md)和[开发指南](../../docs/guides/development.md)。
- [报告总表](../README.md)按桌面发行、离线内核与早期维护、文档与仓库整理分组。新增本次四份记录，累计九组。八组既有版本目录不变。

本地 Ruff 检查和 32 个 Python 文件格式检查通过，50 项 pytest 通过。另核对仓库相对链接、下载文件名、承接 PDF 与九组文档的索引。复核可在仓库根目录执行以下命令。未重新打包安装或在两台个人设备上复测。

```sh
uv run --no-sync ruff check app tests scripts desktop
uv run --no-sync ruff format --check app tests scripts desktop
uv run --no-sync python -m pytest -q
uv run --frozen python scripts/check_reports.py HEAD --staged
git diff --cached --check
```

[问题修复](fixes.md) · [代码解释](code.md) · [项目承接](handover.md)
