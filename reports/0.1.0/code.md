# Agent Lab 0.1.0 代码解释报告

**首个可运行的实验室** · [历史提交 d494e0e](https://github.com/SLPD-oss/Multi-Agent-plantform/tree/d494e0e4738ad7332bb024dc6f50d501a7c34fcb) · [当期更新](update.md) · [当期问题](fixes.md)

> 这份文档在 0.5.0 根据历史源码和当期记录补写。下文的操作及验收口径对应 0.1.0，未重新执行该版的全套验收。

### 一轮决策如何落库

1. `app/core/contracts.py` 约束运行配置和行动。配送与序列校准在 `app/scenarios/` 下各自定义题面和校验，创建时固定初案和回执。
2. `app/core/world.py` 中 `World.views()` 先生成同一轮的成员视图，控制器收集模拟答复。`commit_batch()` 封存候选，调用 Mesa 要求的无参 `step()`。同一档案被多人争写时不按答复速度选赢家。
3. `app/core/store.py` 保存请求、快照与事件。历史和导出读取已存事实，不能重新调用验算器。`app/core/export.py` 区分完整归档与盲评副本。

### 怎么读错例

从 A02 第一轮的验算回执追到方案矩阵。试算区载入的是一份草稿，编辑它不会改写原回执。对照 F01 至 F06，特别留意步数、初案与成员方案混淆、跨世界互斥及关机暂停。
