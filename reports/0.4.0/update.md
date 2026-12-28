# Agent Lab v0.4.0 更新报告

## 会议室体验

本版增加可编辑的甲方像素形象，并让成员在任务说明和方案讨论时做出不同动作。沿用原有的六个席位、研究者确认方案的操作及模拟额度规则。

| 入口 | 体验 |
| --- | --- |
| [电视与形象编辑器](../../docs/screenshots/avatar.png) | 点击电视或「我的形象」，组合发型、发色、肤色、上衣和眼镜。可随机换装、预览、取消或保存。默认头像是虚拟示例。 |
| [任务说明](../../docs/screenshots/briefing.png) | 召集会议后电视亮起，显示甲方头像和动态指示，成员看向电视。任务字幕可展开查看全文。指示条为动画，没有音频采集或播报。 |
| [讨论现场](../../docs/screenshots/discussion.png) | 征集意见后展示本轮已通过校验的发言。发言人、字幕和侧栏同步，其他成员会转身、点头、翻笔记、写字或敲键盘。 |
| 同轮发言回放 | 字幕右侧「下一位」切换已提交的发言，暂停动画后仍然可用。连续运行时每轮轮换画面展示起点。「继续讨论」仍会推进一轮。 |

## 数据与兼容

- 甲方是任务委托方的画面标识，不作为新成员，不增加上下级关系，也不改变原有审批、决策和采纳权。动作与道具无研究统计含义。没有接入真实模型、摄像头或麦克风。
- 本机接口 `GET /api/appearance` 和 `POST /api/appearance` 只读写五个外观选项。桌面端端口变化不影响读回。文件与实验库并列，默认在 `~/.agent-lab/lab.appearance.json`，无照片和身份信息。设置对同一数据目录下的实验通用，历史回放也显示当前外观。
- 沿用 v0.3.0 的实验数据库、模拟脚本、指令、轮次和导出格式，无需数据迁移。旧版自然观察与干预标记保持不变。升级前退出并备份数据目录。已有 Claude Office 授权素材保持原样，新增图层在本项目用 SVG 和 CSS 实现，详见[来源登记](../../docs/third-party.md)。

## 测试与复现

以 Python 3.12 运行以下命令。使用系统 Chromium 时可以将 AGENT_LAB_CHROMIUM 设为其可执行文件路径。AGENT_LAB_SHOTS 可指定截图目录。

```sh
uv sync --frozen --group browser
uv run --no-sync ruff check app tests scripts desktop
uv run --no-sync ruff format --check app tests scripts desktop
uv run --no-sync python -m pytest -q
uv run --no-sync playwright install chromium
uv run --no-sync python tests/browser_smoke.py
```

本地 Linux 通过 Ruff 检查和 31 个文件的格式检查，pytest 43 项通过。Chromium 156 通过完整浏览器流程，外部请求为零。验证了取消换装、跨服务重启读回、无效输入、同源约束、字幕切换、夜间显示、390 像素宽屏幕和会议定案。六人示例从剩余 96 份额度开始召集，首次讨论后剩余 90 份，手动跳转和自动轮换均保持 90 份。

桌面安装包验收已增加六份桌面道具、电视头像和编辑器加载检查。两套成品由本次 GitHub Actions 在对应平台解压运行后发布，提交时尚未在用户个人设备上验证。Mac 版仍使用本地临时签名，未获 Apple 公证。
