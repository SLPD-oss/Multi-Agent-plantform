# Agent Lab v0.3.0 更新报告

## 交付范围

本版把办公室、白板和会议室接到同一个实验。实验仍按轮次结算，请求由本机脚本生成。三个入口使用同一组成员编号、题面和额度。形象、座位、先发言的顺序均不赋予职位。

| 入口 | 操作与预期结果 |
| --- | --- |
| [办公室](../../docs/screenshots/conversation.png) | 成员落座、起身、走动、碰面再返回工位。字幕引用已提交的公开文字并标注轮次。右上角单独暂停人物动画，系统偏好减少动态时默认静止。 |
| [公共留言板](../../docs/screenshots/board.png) | 点击门右边的白板。按轮查看成员消息、定向回复和研究者留言。点消息轮次检查该成员的当轮输入。 |
| 小人或成员列表 | 单独任务只在下一轮投递给指定成员。含“计算”“试算”“验算”的指令会触发示例验算，其他任务生成私人确认笔记。 |
| [会议室](../../docs/screenshots/meeting.png) | 输入集体任务并召集。征集意见和继续讨论各推进一轮。首轮各自提案，之后可比较已收到的同伴提案。先查看验算，再选用并确认，或结束讨论不采纳。 |

使用时可在配送示例中试填“比较三仓配送方案，核对运费和线路数量”。议题关键词可增加费用分项和线路对比。示例脚本无法执行任意自然语言任务。走动是观察动画，停留时长、面对面动作和视觉发言顺序均不能当作决策数据。

## 记录与兼容

- 新增本机接口 `POST /api/runs/{rid}/directions`，通过实验版本与命令编号处理并发及重试。投递不推进时钟。提案必须通过当前题面校验，只有研究者可以采纳。连续运行期间会议也会逐轮推进，请暂停后定案。
- 研究者回看截至游标的记录。成员只收最近两轮的公开消息和本次会议意见，个人任务按成员筛选。成员隔离或单人实验禁用共享交流。
- 打开旧库时 SQLite 补建 `directions` 表。旧公开留言从成功的 POST 行动恢复，缺失的回复字段不补写。退出旧版并备份用户目录下的 `.agent-lab` 后升级，避免新旧程序交替写入同一库。
- 导出保留脱敏指令、干预标记、采纳成绩。成员最佳仅统计 TEST，团队采纳取最近一次确认值。研究者自由输入和消息正文不随导出包发布。原始记录仍在本机，勿公开数据库。
- 新增 59 张固定版本的 Claude Office 原创素材，保留上游 MIT 和排除声明。见[来源登记](../../docs/third-party.md)。

## 本地验收

在 Python 3.12 环境运行下列命令。系统已有 Chromium 时可用 AGENT_LAB_CHROMIUM 指向该可执行文件。

```sh
uv sync --frozen --group browser
uv run --no-sync ruff check app tests scripts desktop
uv run --no-sync ruff format --check app tests scripts desktop
uv run --no-sync python -m pytest -q
uv run --no-sync playwright install chromium
uv run --no-sync python tests/browser_smoke.py
```

Linux 的 Ruff 检查及 29 个文件格式检查通过，pytest 41 项通过。Chromium 156 通过六人走动、贴留言、私有投递、两轮讨论、验算采纳、刷新、历史、导出、窄屏等检查，外部请求为零。另从提交 8456936 导出旧版 app 并生成三轮示例库，升级后恢复 5 条留言，开会并推进至第 4 轮，重启后仍有 6 条发言。原三轮的 frames、events、attempts 数据逐行相同。

## 发布与待核事项

本地 Linux 无法验证 Windows 或 macOS 原生窗口。桌面打包流程从 ZIP 解压运行，新增白板记录、会议室图片与六个座位检查。两套桌面成品和三平台测试由[发布工作流](../../.github/workflows/verify.yml)执行，通过后才发布。未在用户个人 Mac 上验证，也未进行 Apple 公证或商业代码签名。
