## Agent Lab 多智能体实验室桌面版

在下方 **Assets** 中按设备选择压缩包，已内置 Python 与运行依赖。

| 设备 | 文件 | 安装方式 |
| --- | --- | --- |
| Windows 11 x64 | `AgentLab-0.2.0-Windows-x64.zip` | 全部解压后双击 `AgentLab-Setup-x64.exe`，安装完成后从开始菜单启动 |
| Mac M1、M2 等 Apple Silicon | `AgentLab-0.2.0-macOS-arm64.zip` | Finder 解压后将 `Agent Lab.app` 拖入「应用程序」 |

首次启动可看到六人配送实验的第 3 轮。点击工位查看成员当轮输入、行动与回执，或点击「新建实验」从第 0 轮开始。脚本模拟离线运行，无真实模型费用。

- Windows 使用 Microsoft Edge WebView2 运行时。Mac 使用系统 WebKit。
- Windows 安装程序没有商业签名。Mac 版带本地临时签名，未经 Apple 公证。操作系统可能提示或阻止首次启动。请核对随附的 SHA256SUMS.txt 及设备的安全提示。
- 实验数据保存在用户主目录下的 `.agent-lab`。升级前请关闭旧版并备份该目录。关闭桌面窗口会停止本机服务，卸载会保留实验数据。
- GitHub 自动提供的 Source code 为开发者源码。普通用户请下载上述两个带系统名称的 ZIP 之一。
