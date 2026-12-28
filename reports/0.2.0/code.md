# Agent Lab 0.2.0 代码解释报告

**Windows 与 Apple Silicon 桌面发行** · [历史提交 8456936](https://github.com/SLPD-oss/Multi-Agent-plantform/tree/84569368909bcfb9dd922849feace9843f35d7bd) · [当期更新](update.md) · [当期问题](fixes.md)

> 这份文档在 0.5.0 根据历史源码和当期记录补写。下文的操作及验收口径对应 0.2.0，未重新执行该版的全套验收。

### 从图标到窗口

`desktop/launcher.py` 负责桌面启动与异常提示。`app/desktop.py` 在回环地址启动本机服务，通过 pywebview 打开原生窗口。文件锁保护同一个数据目录，避免第二进程误将已有会话当作异常中断。退出时等待控制器处理在途轮次。

### 从源码到压缩包

`desktop/bundle.py` 用 PyInstaller 收集解释器、网页、办公室素材与依赖许可。`desktop/package.py` 在目标平台组装安装器或应用包，再从最终 ZIP 解压验收。Windows 看 WebView2 与 Inno Setup，Mac 看 WebKit、架构和签名。排查时先区分打包缺件、原生窗口启动与应用内核错误。
