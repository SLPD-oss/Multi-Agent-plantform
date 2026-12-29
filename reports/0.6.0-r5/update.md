# Agent Lab 0.6.0-r5 更新报告

## 本次交付

新增[《多智能体实验室｜M0 十项设计决策报告 V1.0》](../../docs/m0-decisions-v1.0.md)及其 [PDF](../../docs/m0-decisions-v1.0.pdf)。从首页、文档目录或本次承接文档均可进入。首页仍提供 v0.6.0 下载，原白皮书和架构说明书原样保留。

报告确认独立 HR 的任命方式、离岗前交接、档案与返聘、墙面纪律表、财务与虚拟工资、上下班、甲方联络室、成员看板和研究者专用记录。未来商店、观察告知实验和两项建议单列，便于开发前复核。随附四份独立报告，累计交接覆盖十五次更新。

## 影响与复核

只修改文档。当前桌面应用仍为 M0 离线脚本版，无界面、模型、数据库、导出格式、安装包或工作流变动。无需升级或迁移。GitHub v0.6.0 发行页已列出 Windows、Mac 两份 ZIP 和校验清单。

- 在仓库根目录执行 `uv run --frozen python -m pytest -q tests/test_reports.py`，报告检查用例 7 项通过。Ruff 检查和格式核对通过。
- 提交前执行 `git diff --cached --check` 及 `uv run --frozen python scripts/check_reports.py HEAD --staged`。提交后可用 `uv run --frozen python scripts/check_reports.py HEAD^` 复核本次增量。
- 复查文档链接、逐版五项记录、PDF 页序和可检索正文。新设计的功能验收须待开发后开展。此次未运行付费服务，未重新打包或在个人设备上复测。
