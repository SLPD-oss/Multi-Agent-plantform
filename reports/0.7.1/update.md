# Agent Lab 0.7.1 更新报告

本次按人事办公室布局反馈做局部调整。办公桌转向，增设相对的两把工作椅。HR 坐在窗侧，单人交接时无论成员编号都坐在桌前。三席等候长椅靠边，满座后两人站在窗侧。档案柜落地，签收单、资料和笔沿桌面排列。

从“研究台 → 人事办公室”启用 HR，在“工作交接”发起一次演练，再切换人事室镜头。[调整前](../../docs/screenshots/hr-070.png) · [调整后](../../docs/screenshots/hr-071.png) · [使用指南](../../docs/guides/usage.md)

座位只影响画面。交接、拒绝、签收、返聘、工资、世界时钟和存档格式不变。直接沿用 0.7.0 数据，无新增迁移和依赖。重启或跳读历史时按已有成员重建座次，画面不能用作到场顺序证据。

## 复现与验收

```sh
uv sync --frozen --group browser
uv run --no-sync ruff check app tests scripts desktop
uv run --no-sync ruff format --check app tests scripts desktop
uv run --no-sync python -m pytest -q
uv run --no-sync playwright install chromium
uv run --no-sync python tests/browser_smoke.py
```

本地 Linux 使用系统 Chromium，可通过 `AGENT_LAB_CHROMIUM` 指定路径并跳过浏览器安装。Ruff 与 67 项测试通过。浏览器验收通过，外部请求为零。核对指定与另聘 HR、非首号成员单独入座、全员到场、离场和折返。按帧检查路线没有进入桌子占地。将联络室和休息间家具的 SVG 与 0.7.0 比较，输出逐字一致。

Windows 安装与启动由[发行工作流](https://github.com/SLPD-oss/Multi-Agent-plantform/actions/workflows/verify.yml)单独记录。Mac 由负责人实机检查。未覆盖每种显示缩放或所有同时改道组合。详见[承接文档](handover.md)。
