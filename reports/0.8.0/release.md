## Agent Lab v0.8.0 · M1 首批 · DeepSeek 与用量核对

[使用指南](https://github.com/SLPD-oss/Multi-Agent-plantform/blob/v0.8.0/docs/guides/usage.md) · [本次四份报告](https://github.com/SLPD-oss/Multi-Agent-plantform/tree/v0.8.0/reports/0.8.0)

在 Assets 中下载设备对应的 ZIP。升级前请先关闭应用，备份用户目录下的整个 `.agent-lab` 文件夹。

| 设备 | 压缩包 | 使用方法 |
| --- | --- | --- |
| Windows 11 x64 | AgentLab-0.8.0-Windows-x64.zip | 完整解压后运行 AgentLab-Setup-x64.exe。需要 WebView2。 |
| Mac Apple Silicon | AgentLab-0.8.0-macOS-arm64.zip | 独立打包后追加。解压后把应用拖入“应用程序”。 |

Windows 使用 SHA256SUMS.txt 核对。Mac 使用 SHA256SUMS-macOS.txt。Windows 无商业签名，Mac 为本地临时签名且未经 Apple 公证。请核实文件来源并遵循系统提示。

### 本次更新

- 保留人事室隔桌面谈和侧边等候席，旧实验继续离线。
- 前往「研究台 → 模型与用量」，连接后可新建单人试跑或六人实验。价格与本地预算手动填写。默认只用当前会话中的密钥。
- 确认联网运行会将各成员可见的信息发给 DeepSeek，并可能计费。下班阻止新派发，已发送的仍可能收费。金额以官方账单为准。
- 按成员和轮次核对用量。实际扣费与估算分列。未知费用需逐笔确认。

本次模型测试使用本机模拟响应，未在真实账户消费。回退时请使用升级前的数据库副本。
