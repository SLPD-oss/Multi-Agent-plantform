# 多智能体实验室 v0.1.1 更新报告

基线为 `a0028b9`。本次修正模拟请求的截止判定，补充跨版本实验溯源和自动验收反馈。成员权限、办公室布局、场景规则、初始矩阵和计量单位保持原样。

[问题修复报告](fixes.md) · [验收记录](verification.txt) · [首版功能](../0.1.0/update.md) · [上次维护修订](../0.1.0-r1/update.md)

## 研究者可以看到的变化

1. 决策请求使用事件循环的同一时钟设置和判定截止点。执行器收到超时取消后仍返回的消息会保留为迟到诊断，无法进入下一轮成员视图。一笔模拟请求仍只结算一次。
2. 导出的 `events.jsonl` 每条记录增加 `core`，标明该轮提交时的内核版本。`config.json` 的 `core` 标明创建世界时的版本，`exported_with` 标明导出时的版本。0.1.0 的旧记录没有版本标记，读取时按 0.1.0 显示。
3. 自动验收失败时，GitHub 检查页会标出 pytest 用例名、阶段及异常类别。移除用例参数，避免在摘要中暴露输入。macOS 验收固定使用 macOS 15 运行器，保留 Windows 和 Ubuntu 验收。更新 setup-uv 动作至 v7。

## 验证与升级

在 Linux 的空目录中用已有 uv 缓存创建新环境。21 个 Python 文件通过 Ruff 检查，28 个 pytest 用例通过。Chromium 浏览器实测创建、运行、暂停、刷新、回放、试算、切换实验和导出，外部请求数为 0。命令见[验收记录](verification.txt)。

另用上一个提交的应用创建一轮六人实验，退出后由 v0.1.1 接续一轮，前后各 6 条行动带有正确的版本号，模拟请求共 12 次，第一轮 A02 的验算回执仍为 797。现有 SQLite 库无须迁移。升级前建议关闭服务并备份用户主目录中的 `.agent-lab`。同一运行在升级前后导出会产生不同内容摘要，合并时应使用一致的归档副本。

在仓库根目录运行 `uv sync --frozen` 和 `uv run --frozen --offline python -m app`，访问 [本机工作台](http://127.0.0.1:8765/)。首版协议仍适用。真实模型、训练和付费均未启用。

## 平台验证边界

前次[自动验收](https://github.com/SLPD-oss/Multi-Agent-plantform/actions/runs/52155548202)中，Ubuntu 通过，Windows 报告和静态检查通过但 pytest 失败，macOS 因未分配到托管运行器而取消。本次提交在托管环境的结论以[对应工作流](https://github.com/SLPD-oss/Multi-Agent-plantform/actions/workflows/verify.yml)为准。Windows 和 M1 个人电脑的断网部署、两台设备配对复核仍须独立验收。
