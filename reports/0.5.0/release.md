## Agent Lab 多智能体实验室桌面版

在下方 **Assets** 中按设备选择压缩包，已内置 Python 与运行依赖。

| 设备 | 文件 | 安装方式 |
| --- | --- | --- |
| Windows 11 x64 | `AgentLab-0.5.0-Windows-x64.zip` | 全部解压后双击 `AgentLab-Setup-x64.exe`，安装完成后从开始菜单启动 |
| Mac M1、M2 等 Apple Silicon | `AgentLab-0.5.0-macOS-arm64.zip` | Finder 解压后将 `Agent Lab.app` 拖入「应用程序」 |

### v0.5.0 · 会议室动作重构

1. 会议坐姿只绘制两条手臂。落笔、举书、键入和发言时，肩、肘、腕在同一画面上联动，移除垂臂重影。沿用原六人形象与办公室步态。
2. 进入会议室，点“召集会议”后“征集意见”。用右上角按钮暂停人物，观察握笔与翻页细节。“下一位”只切换已提交发言。
3. [累计项目承接文档](https://github.com/SLPD-oss/Multi-Agent-plantform/blob/v0.5.0/reports/0.5.0/handover.md) 汇总设计基线和七次更新。详见[历次四份报告](https://github.com/SLPD-oss/Multi-Agent-plantform/blob/v0.5.0/reports/README.md)与[开源来源](https://github.com/SLPD-oss/Multi-Agent-plantform/blob/v0.5.0/docs/third-party.md)。

首次进入空库将停在六人配送示例的第 3 轮。旧库自动恢复历史公开留言。动画和切换场景不推进实验，会议讨论消耗轮次与模拟额度。单人和隔离实验关闭共享交流。研究者干预会写入脱敏导出标记。

本版仍为离线模拟。脚本围绕已有配送或序列题面给出示例，无法理解任意新题。没有真实模型费用。

- Windows 使用 Microsoft Edge WebView2 运行时。Mac 使用系统 WebKit。
- Windows 安装程序没有商业签名。Mac 版带本地临时签名，未经 Apple 公证。操作系统可能提示或阻止首次启动。请核对随附的 SHA256SUMS.txt 及设备的安全提示。
- 实验数据保存在用户主目录下的 `.agent-lab`。升级前请关闭旧版并备份该目录。关闭桌面窗口会停止本机服务，卸载会保留实验数据。
- GitHub 自动提供的 Source code 为开发者源码。普通用户请下载上述两个带系统名称的 ZIP 之一。
