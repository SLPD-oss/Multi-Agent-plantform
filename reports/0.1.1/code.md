# Agent Lab 0.1.1 代码解释报告

**超时判定与跨版本追溯** · [历史提交 7facd82](https://github.com/SLPD-oss/Multi-Agent-plantform/tree/7facd82008505a06a511e0fdfd222a6472165795) · [当期更新](update.md) · [当期问题](fixes.md)

> 这份文档在 0.5.0 根据历史源码和当期记录补写。下文的操作及验收口径对应 0.1.1，未重新执行该版的全套验收。

### 截止时间如何决定记录状态

`app/core/controller.py` 中 `DirectExecutor._send()` 根据事件循环时钟计算绝对截止点，并通过 `asyncio.timeout_at` 触发取消。执行器正常超时记为 `timeout`。若吞掉取消再返回，检查上下文过期状态和同一时钟，记为 `late`。耗时计数器只用于诊断。迟到动作留存供核查，不进入下轮视图。

### 追踪旧实验

创建版本与执行版本可能不同。导出时查 `config.json` 的 `core` 和 `exported_with`，再按轮查 `events.jsonl` 的 `core`。旧行动缺少版本字段时按 0.1.0 解释。排查超时可从 `test_expired_timeout_ignores_coarse_elapsed_timer` 开始。
