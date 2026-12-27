# 多智能体实验室 0.1.0-r1 问题修复报告

## F07　Windows 自动化检查在输出中文时可能失败

[首轮工作流](https://github.com/SLPD-oss/Multi-Agent-plantform/actions/runs/52155249400) 中，Windows 的报告检查以退出码 1 结束，Ubuntu 完成全部验收。云环境访问详细日志时被拒绝，无法直接确认远端异常堆栈。

**复现**　在旧版脚本上以 `PYTHONIOENCODING=cp1252` 运行 `python scripts/check_reports.py beae2ec`。两份报告均被正确读取，输出中文成功提示时出现 `UnicodeEncodeError`，退出码为 1。这是本地已复现的兼容缺陷，远端首次失败的确切原因尚无法从日志确认。

**修正**　报告检查和浏览器验收的命令行入口显式使用 UTF-8。工作流为 Python 子进程统一设置 UTF-8。保留报告成对出现、中文说明、版本号和最低正文长度检查。未跳过 Windows 或其他系统的测试。

**回归**　相同环境变量下，报告检查、静态检查、26 个单元与集成用例及真实浏览器验收均通过。另将 GitHub 提示依赖旧 Node 运行时的两个官方动作更新至 v6。复跑结论见[本次工作流](https://github.com/SLPD-oss/Multi-Agent-plantform/actions/workflows/verify.yml)。

[本次更新报告](update.md) · [首版问题清单](../0.1.0/fixes.md)
