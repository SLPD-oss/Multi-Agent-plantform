# Agent Lab · 多智能体实验室

**v0.5.0 桌面应用**　[下载 Windows 或 Mac 安装包](https://github.com/SLPD-oss/Multi-Agent-plantform/releases/latest)

**最新文档修订 0.5.0-r1**　[项目承接文档](reports/0.5.0-r1/handover.md) · [承接 PDF](reports/0.5.0-r1/handover.pdf) · [更新报告](reports/0.5.0-r1/update.md) · [问题修复报告](reports/0.5.0-r1/fixes.md) · [代码解释报告](reports/0.5.0-r1/code.md)

**首次接手**　承接文档第 2–5 节逐版列出更新、修复、交付内容与遗留问题的去向。第 6 节列出当前未结事项，第 7–8 节说明未来功能和验收条件。原始记录见[历次四份报告总表](reports/README.md)。本次不需要重装应用。

在 Releases 页的 Assets 中按设备选择 ZIP。压缩包内含实验室、Python 运行环境、依赖和中文安装说明。GitHub 自动生成的 Source code 供开发者使用。

| 设备 | 下载文件 | 安装方式 |
| --- | --- | --- |
| Windows 11 x64 | [Windows-x64.zip](https://github.com/SLPD-oss/Multi-Agent-plantform/releases/download/v0.5.0/AgentLab-0.5.0-Windows-x64.zip) | 全部解压，双击 `AgentLab-Setup-x64.exe`，安装后从开始菜单打开 |
| Mac M1 等 Apple Silicon | [macOS-arm64.zip](https://github.com/SLPD-oss/Multi-Agent-plantform/releases/download/v0.5.0/AgentLab-0.5.0-macOS-arm64.zip) | 在 Finder 中解压，将 `Agent Lab.app` 拖进「应用程序」 |

Windows 使用系统 WebView2，Mac 使用系统 WebKit。本版没有商业代码签名，Mac 仅有本地临时签名，未通过 Apple 公证。首次打开可能出现系统警告或阻止启动。请核对发行页的 SHA256SUMS.txt 和设备安全设置。详见 [Windows 说明](desktop/windows.txt) 和 [Mac 说明](desktop/macos.txt)。

[首版验收记录](reports/0.1.0/verification.txt) · [跨平台验收](https://github.com/SLPD-oss/Multi-Agent-plantform/actions/workflows/verify.yml)

用 Claude Office 的像素办公室观察一组没有预设职位的成员。单击小人查看某一轮实际收到的信息、提交的动作及回执。第一套任务是六人三仓配送，另附一个序列排序任务，用于验证场景可替换。

![六人办公室，成员离座交流并显示对应轮次的留言](docs/screenshots/conversation.png)

## 会议室里的你

切换到会议室，点击墙上的电视或「我的形象」。在[像素形象编辑器](docs/screenshots/avatar.png)里选择发型、发色、肤色、上衣和眼镜，或者点「换个造型」随机搭配。保存后，桌面端重启也会记住这套造型。

- 你以甲方身份发布委托。输入议题并点击「召集会议」，成员会[看向屏幕](docs/screenshots/briefing-050.png)。点下方的任务字幕可以展开全文。头像只在本机显示，不占用成员名额，不授予任何职位或额外权限。
- 点击「征集意见」，成员会在讨论中转头、翻页、写字或用电脑。字幕和侧栏同步标出发言人。点击字幕右侧「下一位」只回放已提交的发言。点击「继续讨论」才会再推进一轮。
- 右上角可暂停人物动画，仍能手动翻看发言。桌面小道具、手势和画面播放顺序均不作为实验观测数据。形象设置独立保存在本机数据目录的 `lab.appearance.json` 中，无需上传真人照片，不进入成员输入或导出包。

会议室沿用六个人物的脸和服装配色。每人只有一双手，写字、翻书、打字和发言时，手腕带动肘部与衣袖。动作逻辑参考 Pixel Agents 和 Godot，详见[开源来源与许可](docs/third-party.md)。

![会议室内成员轮流讨论、记笔记并查看笔记本电脑](docs/screenshots/meeting-050.png)

## 走动、留言和会议

- **看交流**　成员在电脑前落座、起身、沿走道靠近。字幕引用公开记录，点击可打开[公共留言板](docs/screenshots/board.png)。右上角小人图标控制动画。动画与实验时钟独立，暂停实验时仍可观看。走动路线和停留时间没有研究统计含义。
- **公共留言**　点击门右边贴着便签的白板。按轮次查看成员的发言与回复，点轮次可追溯原始行动。研究者可发布留言，成员只读最近两轮。单人或隔离实验关闭共享渠道。
- **单独任务**　点小人 → 单独布置任务 → 发送任务 → 单步。只有该成员在下一轮收到任务。含“验算”“试算”或“计算”时脚本提交当前题面的示例方案，其他任务用私人笔记确认。
- **集体任务**　切至[会议室](docs/screenshots/briefing-050.png)，写下议题，点「召集会议」再「征集意见」。首轮提出方案，点「继续讨论」让成员对照此前提案。配送议题可写“运费”或“线路”来查看细项。选择「查看验算」可独立检查，返回现场后点「选用此案」并确认。也可以直接结束讨论，保留记录。
- **实验边界**　就绪或暂停时下达指令。切换场景、回看、试算和确认不消耗额度，推进讨论使用正常轮次和每人一份模拟额度。连续运行会连续讨论，选案前请暂停。单独任务尚未投递时请先推进一轮。研究者发言、派发任务或开会会标记干预，请把自然观察实验分开运行。

升级前退出旧版并备份用户目录下的 `.agent-lab`。打开旧库时自动补建指令表，从已成功提交的公开消息恢复历史留言。旧消息缺失的回复关系保持空白。

**当前成员按固定脚本行动，适合检验实验流程。** 没有模型权重、真实 API 调用、训练或资金支出。样例不能用于推断真实智能体自主分工、领导形成或论文效应。

## 从源码运行浏览器版

使用 [uv](https://docs.astral.sh/uv/getting-started/installation/) 和 Python 3.12。首次安装依赖需要联网。Windows PowerShell、macOS 终端和 Linux 终端均可在仓库根目录执行下列命令。

```sh
uv python install 3.12
uv sync --frozen
uv run --frozen --offline python -m app
```

浏览器打开 [本机实验室](http://127.0.0.1:8765/)。首次进入空库会建立一份独立的三轮示例，停在第 3 轮。刷新页面不会重新派发请求。按 Ctrl+C 关闭服务。

- **看首轮**　打开「行动轨迹」，点击第 01 轮 A02。可看到 725 的可变运费、4 条线路的 72 启用费和总成本 797。再点「在验算页查看方案」检查矩阵。A04、A05 的档案争用应当同时被拒绝。
- **新建实验**　选择 T1、T2、T3 或序列校准。新世界从第 0 轮开始，支持 1 至 6 名成员、1 至 100 轮、1 至 600 份模拟额度。可设置成员隔离、记忆窗口，以及固定、事件、混合调度。每个模拟请求占 1 份额度。
- **推进和回放**　下方按钮依次为连续运行、单步和结束。运行时可暂停。速度只改变两轮间的间隔。拖动时间轴浏览已提交轮次，点击「返回最新」恢复控制。回放不自动暂停后台运行。结束后可回放和导出。
- **核对异常**　已保存的回复在重试时复用。在途请求若中断且结果未知，系统会暂停。研究者确认核对后，每条未知请求计 1 份模拟额度并注明结果缺失，再单步补交。此规则只用于 M0 模拟账本。
- **导出**　顶部「导出」下载完整运行的脱敏 ZIP。单独提供 `blind.csv` 给盲评人，整个 ZIP 含实验条件。初案、最佳成员提交和团队采纳分列。未出现有效提交或尚未采纳时对应列留空。团队采纳取最近一次确认值，`config.json` 保留脱敏指令，`events.jsonl` 从首次干预后的下一轮开始标记。

桌面版使用系统分配的本机端口，关闭窗口会停止服务。源码浏览器版使用下述端口设置。两种入口共用同一份实验数据，同一数据目录同时只运行一个进程。数据库默认保存在用户主目录的 `.agent-lab/lab.sqlite3`，其中含未脱敏研究者记录。关闭服务后备份整个目录。可用环境变量 `AGENT_LAB_DATA` 和 `AGENT_LAB_PORT` 指定其他目录或端口。不要将研究者接口暴露到公网上。

## 验收与归档

```sh
uv run --frozen ruff check app tests scripts
uv run --frozen ruff format --check app tests scripts
uv run --frozen python -m pytest -q
uv sync --frozen --group browser
uv run --frozen --group browser playwright install chromium
uv run --frozen --group browser python tests/browser_smoke.py
```

浏览器验收会启动临时服务和空数据库，拦截外部浏览器请求。若已有 Chromium，可设置 `AGENT_LAB_CHROMIUM` 为可执行文件路径，省去浏览器下载。可选的 `AGENT_LAB_SHOTS` 指向已建好的截图目录。

两个本机独立导出包可在离线状态下核对并合并世界汇总。命令只生成新 CSV，相同运行且内容相同会去重，同一编号有差异时停止，保留两份源包。只处理可信来源的 M0 导出，摘要用于检查文件一致性。

```sh
uv run --frozen --offline python -m app.merge device-a.zip device-b.zip --output combined.csv
```

## 桌面版构建

在目标系统使用 `uv sync --frozen --group desktop`，然后依次运行 `uv run --no-sync python desktop/bundle.py` 和 `uv run --no-sync python desktop/package.py`。Windows 构建机还需 Inno Setup 6。Mac 构建机使用 Apple Silicon 和系统签名工具。第二步会从新建压缩包解压、在临时目录安装并运行一轮本机验收。

[桌面入口](desktop/launcher.py) 管理启动提示和测试模式，[本机服务](app/desktop.py) 管理窗口、线程及退出时结算。GitHub 仅在主分支提交说明以 `release: ` 开头时构建候选安装包。发布还需三个平台测试、两份成品验收和对应版本的发布说明全部就绪。

## 代码审阅

| 入口 | 重点 |
| --- | --- |
| [场景与动作契约](app/core/contracts.py) · [场景注册](app/scenarios/__init__.py) | 配置冻结、五种动作、替换任务 |
| [配送](app/scenarios/delivery.py) · [独立枚举测试](tests/test_delivery.py) | 运量限制、固定成本、基准校验 |
| [世界](app/core/world.py) · [脚本](app/core/mock.py) | 谁能看到什么、同轮争用、模拟行动 |
| [控制器](app/core/controller.py) · [SQLite 存储](app/core/store.py) | 暂停、幂等、请求结算、崩溃恢复 |
| [API](app/api.py) · [NiceGUI 入口](app/__main__.py) · [交互组件](app/web/lab.js) | 创建、现场、成员检查、回放、试算 |
| [协作指令](app/core/collaboration.py) · [离线脚本](app/core/mock.py) | 单独投递、留言、会议提案及确认 |
| [会议坐姿](app/web/meeting-actor.js) · [关节计算](app/web/meeting-motion.js) | 头部裁剪、手腕定位、手肘弯曲、纸页和键盘 |
| [导出](app/core/export.py) · [归档合并](app/merge.py) | 脱敏、盲评、重复与冲突判定 |

工程设计见[白皮书 V1.0](docs/whitepaper-v1.0.md)与[架构设计说明书 V1.0](docs/architecture-v1.0.md)。更新要求见 [AGENTS.md](AGENTS.md)。办公室素材使用 [W17ant/Claude-Office](https://github.com/W17ant/Claude-Office) 默认原创场景和人物，详见[第三方许可](docs/third-party.md)。
