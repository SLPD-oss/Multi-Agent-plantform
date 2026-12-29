# Agent Lab 0.6.0-r1 更新报告

本次修订针对 0.6.0 的安装包验收。首轮推送的 Linux 和 Windows 浏览器检查已通过，Windows 安装版在留言板检查后未完成会议验证。首次发行尚未完成，桌面版本仍为 0.6.0。新增的[功能与使用入口](../0.6.0/update.md)保持不变。

原生窗口在临时示例中先核对会议室为空、六人留在办公室，再填入议题并点击召集。到齐后检查桌面道具和头像，推进一轮，切回办公室确认成员仍在会议室。保留 24 次请求和 24 条导出事件的检查。只在打包时使用的验收代码发生变化，用户启动路径、实验配置、数据库、权限和费用均不变。

本地执行 `uv run --frozen --group browser python -m pytest -q`、Ruff 检查及格式校验。使用临时 Chromium 窗口适配器执行桌面回调，六个阶段全部完成。原生复核需在对应平台执行 `uv sync --frozen --no-dev --group desktop`、`uv run --no-sync python desktop/bundle.py`、`uv run --no-sync python desktop/package.py`。Windows WebView2、macOS WebKit 和签名以本次 [Actions](https://github.com/SLPD-oss/Multi-Agent-plantform/actions) 结果为准。
