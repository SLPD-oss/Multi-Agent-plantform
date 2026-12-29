# Agent Lab 0.8.0 更新报告

[使用指南](../../docs/guides/usage.md#deepseek) · [问题修复](fixes.md) · [代码解释](code.md) · [项目承接](handover.md)

## 从 M0 进入 M1

人事室微调已在 [0.7.1](../0.7.1/update.md) 独立发布。[Windows 安装与发布](https://github.com/SLPD-oss/Multi-Agent-plantform/actions/runs/52479470703)通过。本次保留隔桌面谈位、侧边等候区和门口通道。第一个联网版本聚焦 DeepSeek 单一服务商，覆盖单人试跑和同轮六人独立决策。原实验、默认示例和普通新建入口继续使用离线脚本。

## 使用路径和行为变化

1. 进入「研究台 → 模型与用量」，在密码框连接。可查模型、账户币种、充值余额与赠金。官方控制台和价格页用系统浏览器打开。密钥默认只在本次会话使用，Windows、Mac 可选系统凭据库。退出后不会自动读取。
2. 新建联网实验时手动填写模型对应的三项费率、价格日期、请求次数上限、预算和输出上限。初始设定为一轮。默认无职业，沿用原先的对照设置。创建、上班、回放均不会请求模型决策。
3. 单步或开始连续运行前单独确认外发范围。所有可行动成员先取得同轮独立输入，按每批至多两人派发。模型可选动作以原世界和个人权限为准。公开发言在提交后才能投递。停工阻止后续请求，已发出的可能继续收费。
4. 研究台按成员、轮次、近 60 秒筛选请求。展示输入、缓存命中和未命中、输出 Token、时间、响应状态、预留、估算和手工核实的金额。用量缺失时不能直接认定免费，未知费用阻止继续运行。虚拟工资与实际消费互不改变。

## 数据及兼容

新增 SQLite `cost` 表，关联旧请求编号。旧配置没有 `live` 时仍按原方式运行。导出保留七个文件，`worlds.csv` 和事件流区分来源，`ledger.jsonl` 增加用量与币种。研究者批注、认证密钥、供应商流水号与隐藏推理不进入导出。原始数据库含用户输入，应留在可信设备。升级前关闭软件备份整个 `.agent-lab`，回退只读升级前的副本。

## 可复现验收

```sh
uv sync --frozen --group browser
uv run --no-sync playwright install chromium
uv run --no-sync ruff check app tests scripts desktop
uv run --no-sync ruff format --check app tests scripts desktop
uv run --no-sync python -m pytest -q
uv run --no-sync python tests/browser_smoke.py
uv run --no-sync python -m tests.browser_provider
```

本地 Ruff 及 91 项测试通过，其中 24 项新增模型与费用测试。Chromium 原有流程和研究台入口通过，浏览器外部请求为零。独立浏览器测试使用本机替身，取消时零次派发，确认后一次，已完成明细与手工核对，并检查窄屏宽度。Windows 安装、启动及发布以[正式工作流](https://github.com/SLPD-oss/Multi-Agent-plantform/actions/workflows/verify.yml)对应提交为准。

## 验证边界

未使用真实 API Key，未消耗付费余额。当前环境访问价格文档返回 HTTP 403，未写入预设费率。尚需在授权后核对真实模型的 JSON 输出、缓存分项、延迟、计费与账单匹配能力。系统凭据读写目前由替身测试，Mac 实机由项目负责人验收。自动招聘、正式多模型对照、训练与批量论文实验均未启动。
