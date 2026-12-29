## Agent Lab 多智能体实验室桌面版

在下方 **Assets** 中按设备选择压缩包，已内置 Python 与运行依赖。

| 设备 | 文件 | 安装方式 |
| --- | --- | --- |
| Windows 11 x64 | `AgentLab-0.6.0-Windows-x64.zip` | 全部解压后双击 `AgentLab-Setup-x64.exe`，安装完成后从开始菜单启动 |
| Mac M1、M2 等 Apple Silicon | `AgentLab-0.6.0-macOS-arm64.zip` | Finder 解压后将 `Agent Lab.app` 拖入「应用程序」 |

### v0.6.0 · 三房间监控和成员对照设置

- 点击办公室、会议室和休息间只切换画面。试试「两人小休」，观察两人从门口走出去，另外四人继续工作。召集会议后，从不同房间出发的成员会依次入场，散会后返回工位。
- 办公室出现三点气泡时，点击提示可打开留言板。在新实验中可选有限轮数的休息闲聊，默认关闭。会议支持不带提案的自由发言。
- 点击人物展开「成员设置」，可复制配置新建对照实验。默认无身份与层级，职业不会赋予权限。旧实验保留原会议规则。

[操作指南](https://github.com/SLPD-oss/Multi-Agent-plantform/blob/v0.6.0/docs/guides/usage.md) · [本次四份报告](https://github.com/SLPD-oss/Multi-Agent-plantform/tree/v0.6.0/reports/0.6.0)

首次进入空库将停在六人配送示例的第 3 轮。旧库自动恢复历史公开留言。动画和切换场景不推进实验，会议讨论消耗轮次与模拟额度。单人和隔离实验关闭共享交流。研究者干预会写入脱敏导出标记。

本版仍为离线模拟。脚本围绕已有配送或序列题面给出示例，无法理解任意新题。没有真实模型费用。

- Windows 使用 Microsoft Edge WebView2 运行时。Mac 使用系统 WebKit。
- Windows 安装程序没有商业签名。Mac 版带本地临时签名，未经 Apple 公证。操作系统可能提示或阻止首次启动。请核对随附的 SHA256SUMS.txt 及设备的安全提示。
- 实验数据保存在用户主目录下的 `.agent-lab`。升级前请关闭旧版并备份该目录。关闭桌面窗口会停止本机服务，卸载会保留实验数据。
- GitHub 自动提供的 Source code 为开发者源码。普通用户请下载上述两个带系统名称的 ZIP 之一。
