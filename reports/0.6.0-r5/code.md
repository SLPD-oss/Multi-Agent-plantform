# Agent Lab 0.6.0-r5 代码解释报告

## 现有调用路径

本次只归档[设计决策](../../docs/m0-decisions-v1.0.md)。以下函数说明 v0.6.0 已有行为，供未来接手者定位。此修订没有修改函数、配置、接口或数据表。

| 现有位置 | 输入、处理和输出 | 后续设计须保留的边界 |
| --- | --- | --- |
| [world.py](../../app/core/world.py) 的 Member.view 与 World.views | 根据轮初快照为每人构造可见输入和可用动作。 | 研究者标签、未启用制度和他人私人记录不能进入成员视图。 |
| [controller.py](../../app/core/controller.py) 的 Controller.advance 与 DirectExecutor.collect | 读取快照，生成全员视图，检查资格，预留模拟额度，收集或复用响应，再由 World.commit_batch 和存储层完成提交。 | 下班需要覆盖所有派发入口。当前暂停逻辑不代表已经实现未来的下班流程。 |
| [export.py](../../app/core/export.py) 的 archive | 读取已存记录，输出归档字节。 | 未来的研究者批注、盲评副本和成员输入必须各自过滤。查询不能触发推理。 |

## 本次如何检查

[scripts/check_reports.py](../../scripts/check_reports.py) 的 check 读取基线与暂存区或提交之间的差异，检查四份独立文档、中文标题、正文、历史保护和两级索引。运行 `uv run --frozen python -m pytest -q tests/test_reports.py` 可复核异常路径。此检查不验证研究设计与应用行为，需另外审阅决策报告、累计承接表和 PDF。
