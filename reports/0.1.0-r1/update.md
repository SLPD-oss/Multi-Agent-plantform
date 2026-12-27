# 多智能体实验室 0.1.0-r1 更新报告

**范围**　基于 `d494e0e` 的自动化验收兼容修订。应用仍为 v0.1.0。前端、仿真、记忆、账本、导出格式和本机数据保持原样，无须迁移。

[本次问题修复报告](fixes.md) · [M0 功能与验收](../0.1.0/update.md) · [工作流记录](https://github.com/SLPD-oss/Multi-Agent-plantform/actions/workflows/verify.yml)

首轮 GitHub Actions 的 Ubuntu 验收已通过，Windows 在检查报告时退出。现在报告脚本、浏览器验收脚本的标准输出和错误输出都显式采用 UTF-8。工作流为三个系统设置一致的 Python 文本编码，并更新 checkout、setup-python 动作以消除旧版 Node 运行时告警。

## 本地复核

在 Linux 的独立目录重新创建虚拟环境，设置 `PYTHONIOENCODING=cp1252` 模拟非中文输出环境。

| 检查 | 结果 |
| --- | --- |
| `python scripts/check_reports.py beae2ec` | 正常输出「报告齐全 0.1.0」 |
| `ruff check app tests scripts` 和 `ruff format --check app tests scripts` | 通过，共 20 个 Python 文件 |
| `python -m pytest -q` | 26 项通过，12.09 秒 |
| `python tests/browser_smoke.py` | Chromium 156 验收通过，外部浏览器请求 0，中文结果正常写出 |

依赖同步与浏览器执行环境沿用[首版验收命令](../0.1.0/verification.txt)。本修订提交时，Windows 和 macOS 的复跑结果尚未产生。云端各系统的状态可按本次提交核对工作流记录，目标设备的离线验收独立记录。
