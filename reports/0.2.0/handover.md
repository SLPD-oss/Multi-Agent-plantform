# Agent Lab 0.2.0 项目承接文档

**Windows 与 Apple Silicon 桌面发行** · [历史提交 8456936](https://github.com/SLPD-oss/Multi-Agent-plantform/tree/84569368909bcfb9dd922849feace9843f35d7bd) · [当期更新](update.md) · [当期问题](fixes.md)

> 这份文档在 0.5.0 根据历史源码和当期记录补写。下文的操作及验收口径对应 0.2.0，未重新执行该版的全套验收。

承接 v0.1.1 的离线世界和跨版本溯源。桌面窗口和浏览器入口共用本机实验数据。Windows x64 使用当前用户安装器，Apple Silicon 解压拖入应用程序。操作见 [该版说明](release.md)。

### 接手复核

关闭旧程序，备份用户目录下的 `.agent-lab`。在临时目录启动成品。示例单步至第 4 轮，应有 24 次模拟请求和 24 条事件。重复打开应被阻止，关闭后原端口释放，重启仍能读到快照。另见 [验收记录](verification.txt)。

### 风险与后续

Mac 仅本地签名，Windows 无商业签名。Linux 本地打包曾缺少发行版证书清单，未发布 Linux 安装版。下一阶段把办公室、留言与集体任务接入同一份实验记录，保持画面和计量分离。
