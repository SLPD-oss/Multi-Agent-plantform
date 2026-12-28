# Agent Lab 0.5.0-r1 更新报告

**范围**　仅修订项目交接资料。应用仍为 [v0.5.0](https://github.com/SLPD-oss/Multi-Agent-plantform/releases/tag/v0.5.0)，无须安装或迁移数据库。

## 怎么使用

- [累计承接文档](handover.md)和 [PDF](handover.pdf) 覆盖从设计基线到本次文档修订的历史。第 2–5 节按同一组五项查找某一版的变化、解决的问题、交付内容和验证、遗留事项及后续功能。
- 第 6 节专列当前仍未解决或缺少证据的问题。第 7–8 节说明未来功能、授权要求、研究数据和验收条件。第 9–11 节保留工程入口、复现、备份与回退。
- 仓库首页、[报告总表](../README.md)、[工程约定](../../AGENTS.md)和[提交审阅清单](../../.github/pull_request_template.md)同步更新。保留七组旧报告，新增本次四份文档，共八组 32 份核心文档。

## 核对范围

核对了全部七个应用或维护版本的更新、修复、承接资料、提交和 GitHub 工作流状态。早期两次 Windows 失败可确认步骤，详细日志下载受限，原因保留为未确认。0.5.0 两套成品的通过状态来自[该版工作流](https://github.com/SLPD-oss/Multi-Agent-plantform/actions/runs/52250117891)。

本地运行以下命令，Ruff 检查及 32 个 Python 文件格式检查通过，50 项 pytest 通过。另核对五项条目覆盖、文档相对链接和 PDF 逐页排版。应用代码、界面、依赖、数据库和发布流程无改动。本次本地未重做桌面安装和物理双机试验。

```sh
uv run --no-sync ruff check app tests scripts desktop
uv run --no-sync ruff format --check app tests scripts desktop
uv run --no-sync python -m pytest -q
uv run --frozen python scripts/check_reports.py HEAD --staged
git diff --cached --check
```

另见[问题修复](fixes.md)和[代码解释](code.md)。
