[项目首页](../README.md) · [历次报告](../reports/README.md) · [下载应用](https://github.com/SLPD-oss/Multi-Agent-plantform/releases/latest)

# 文档目录

## 使用与接手

| 资料 | 适合查阅的内容 |
| --- | --- |
| [使用指南](guides/usage.md) | 两种系统的安装步骤、示例、单独任务、公共板、会议、回放与归档 |
| [开发指南](guides/development.md) | Python 环境、核心模块、接口、测试、桌面构建与四份文档的交付流程 |
| [项目承接与版本记录](../reports/README.md) | 当前可运行状态、遗留事项、后续功能、分版本更新与修复证据 |

## 研究与架构

白皮书与架构说明书记录初始设计。M0 决策报告补充收尾范围和后续实验条件。v0.7.0 已支持拒绝交接与部分延续返聘，v0.7.1 调整人事室座位。v0.8.0 新增可选的 [DeepSeek 实验](guides/usage.md#deepseek)，详见[本次承接和验收记录](../reports/0.8.0/handover.md)。

| 文档 | 内容 | 阅读方式 |
| --- | --- | --- |
| M0 十项设计决策报告 | 独立人事、班次、薪酬、个人档案、研究记录及后续验收 | [在线](m0-decisions-v1.0.md) · [PDF](m0-decisions-v1.0.pdf) |
| 总体架构与工程实施白皮书 | 三条研究线、物流场景、研究边界与实施顺序 | [在线](whitepaper-v1.0.md) · [PDF](whitepaper-v1.0.pdf) |
| 架构设计说明书 | 模块依赖、轮次提交、权限、数据模型、恢复和验收 | [在线](architecture-v1.0.md) · [PDF](architecture-v1.0.pdf) |
| 第三方来源 | Claude Office 素材、Pixel Agents 与 Godot 动作逻辑、桌面依赖和许可 | [来源登记](third-party.md) |

## 仓库目录

| 目录 | 用途 |
| --- | --- |
| [app/](../app/) | [实验内核](../app/core/) · [题面与验算](../app/scenarios/) · [界面与素材](../app/web/) |
| [desktop/](../desktop/) | 桌面启动、安装器与打包脚本 |
| [docs/](./) | 使用与开发指南、研究设计、架构说明和[界面截图](screenshots/) |
| [reports/](../reports/) | 每次更新的四份报告、当期发行说明及历史验收记录 |
| [tests/](../tests/) | 单元测试、集成测试与浏览器验收 |
| [scripts/](../scripts/) · [.github/](../.github/) | 报告检查、提交审阅清单和跨平台工作流 |
