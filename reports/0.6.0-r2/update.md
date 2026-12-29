# Agent Lab 0.6.0-r2 更新报告

项目负责人已反馈这次 Mac 实际使用符合预期。今后工程侧负责 Windows 自动验证，项目负责人负责 macOS 实际测试。开发时保留设计推敲、代码审阅、注释、权限和数据边界检查，减少重复执行及等待队列的时间。

普通推送和拉取请求仅在 Windows 跑报告检查、Ruff、单测和浏览器验收。正式发行时 Windows 安装包仍须解压、安装、启动并卸载。通过后先发布 Windows，另一个流程按同一提交制作 Mac 安装包。Mac 仅做打包必需的签名和归档完整性检查。两个平台的下载文件可能分时上架。

应用版本仍为 0.6.0。实验程序、数据库、研究条件、消息、计量均未修改。工程约定、使用与开发指南已同步。已通过 Ruff、`bash -n scripts/publish.sh`、`uv run --frozen python -m pytest -q tests/test_desktop.py` 的 3 项测试和本地 7 组发布模拟。新工作流真实执行结果需按 [Actions](https://github.com/SLPD-oss/Multi-Agent-plantform/actions) 核对。本次不重跑 Mac 测试。
