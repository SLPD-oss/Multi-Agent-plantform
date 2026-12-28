# Agent Lab 0.5.0 更新报告

基于 `02b2fb2` 的会议室改进。配套阅读 [问题修复](fixes.md) · [代码解释](code.md) · [项目承接](handover.md)。

## 画面变化

| 观察入口 | 这次可以看到什么 |
| --- | --- |
| [任务说明](../../docs/screenshots/briefing-050.png) | 甲方在电视说明议题时，六人抬头，双臂搁在桌面附近。近排椅背盖住腰部。 |
| [方案讨论](../../docs/screenshots/meeting-050.png) | 发言人伸手示意。其他人倾听、敲键、握笔、举书。原站姿只保留头部，手臂跟随手腕和道具。 |
| 暂停和回放 | 右上角暂停人物会同时停住肘、腕、衣袖和桌面动作。仍可手动跳到下一条已提交发言。 |
| 办公室 | 保留现有人物步态、工位、碰面、标签、公共板和个人任务。 |

动作参考 [Pixel Agents 与 Godot 的两个 MIT 实现](../../docs/third-party.md)，在本地用 JS 和 SVG 实现。保留现有 Claude Office 模型外观及办公室素材。没有新增网络服务、游戏运行库或模型调用。

## 工程归档

- 首次加入独立代码解释和累计项目承接文档。0.1.0、0.1.0-r1、0.1.1、0.2.0、0.3.0、0.4.0 每版补写两份，六版原始报告不改动。连同当前版本，合计七组、28 份核心文档。[总表](../README.md) 可逐版查阅。
- 工程约定、PR 清单及三平台工作流统一要求四份文档。报告检查脚本同时核对暂存变更或已提交的树、标题、内容、索引和历史保留。补写旧版不能代替本次四份新文档。

## 复现与验证

从空数据目录启动，进入会议室并召集会议。先观察说明阶段，再征集意见，暂停、手动切到下一位、恢复动画，最后继续讨论并确认一案。以下命令在仓库根目录使用 Python 3.12，浏览器可用已安装的 Chromium 并设置 AGENT_LAB_CHROMIUM。

```sh
uv sync --frozen --group browser
uv run --no-sync ruff check app tests scripts desktop
uv run --no-sync ruff format --check app tests scripts desktop
uv run --no-sync python -m pytest -q
uv run --no-sync python tests/browser_smoke.py
uv run --frozen python scripts/check_reports.py HEAD --staged
```

本地 Linux 的 50 项 pytest 通过。Chromium 156 验收通过，外部请求为 0。测试覆盖每席双臂双手、暂停、两侧手臂可达范围、书边握点、交替落键、六种活动切换、日夜与窄屏、目标方案确认以及历史和导出。验收样例中首次讨论前后模拟余额为 96 和 90，回放发言后保持 90。报告检查的七个新增用例包含逐份缺失、历史修改及删除、暂存区与提交、纯补档拒绝和首页链接。

## 升级影响

0.5.0 沿用 0.4.0 的数据库、头像设置、指令与导出结构，新增行动仍按既有字段标记实际执行版本。升级前关闭旧程序并备份 `.agent-lab`。原生 WebKit 和 WebView2 的自动检查随成品构建执行，结果应查 GitHub Actions。尚未在用户的两台个人设备上逐帧实测。Mac 仍未公证，Windows 未使用商业签名。M0 延续脚本模拟。
