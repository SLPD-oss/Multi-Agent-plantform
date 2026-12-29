[首页](../../README.md) · [文档目录](../README.md) · [使用指南](usage.md)

# 开发指南

## 从源码运行浏览器版

使用 [uv](https://docs.astral.sh/uv/getting-started/installation/) 和 Python 3.12。首次安装依赖需要联网。Windows PowerShell、macOS 终端和 Linux 终端均可在仓库根目录执行下列命令。

```sh
uv python install 3.12
uv sync --frozen
uv run --frozen --offline python -m app
```

浏览器打开 [本机实验室](http://127.0.0.1:8765/)。首次进入空库会建立一份独立的三轮示例，停在第 3 轮。刷新页面不会重新派发请求。按 Ctrl+C 关闭服务。

桌面版使用系统分配的本机端口，关闭窗口会停止服务。源码浏览器版使用下文的端口设置。两种入口共用同一份实验数据，同一数据目录同时只运行一个进程。数据库默认保存在用户主目录的 `.agent-lab/lab.sqlite3`，其中含未脱敏研究者记录。关闭服务后备份整个目录。可用环境变量 `AGENT_LAB_DATA` 和 `AGENT_LAB_PORT` 指定其他目录或端口。不要将研究者接口暴露到公网上。

## M1 调试边界

默认离线。用 `uv run --no-sync python -m pytest -q tests/test_deepseek.py` 复测。通过 `create_api(..., provider=DeepSeek(httpx.MockTransport(handler)))` 注入本机替身。CI 不读取真实账户或系统密钥。仅在获得单独授权后，才用不含研究隐私的题面核对真实接口与账单。

本机 `GET /api/provider` 只读会话状态。`POST /api/provider` 负责显式连接、刷新、断开与系统凭据操作。新建实验时可附 `live` 配置，模型须来自当前可用列表。联网单步和连续运行要求 `paid=true`，单步返回后轮询本机状态。`POST /api/runs/{rid}/reconcile` 提交请求编号、版本、币种、实付金额与确认标识。以上连接、付费和对账写入均须同源并携带 `X-Agent-Lab: local`。这些保护用于隔离普通网页，不提供多用户身份认证。不要记录请求体、认证头或服务商错误原文。

## 代码审阅

| 入口 | 重点 |
| --- | --- |
| [场景与动作契约](../../app/core/contracts.py) · [场景注册](../../app/scenarios/__init__.py) | 配置冻结、普通行动与会议发言、替换任务 |
| [配送](../../app/scenarios/delivery.py) · [独立枚举测试](../../tests/test_delivery.py) | 运量限制、固定成本、基准校验 |
| [模型接口](../../app/core/deepseek.py) · [费用表](../../app/core/billing.py) · [研究台](../../app/web/model-panel.js) | 独立请求、用量解析、预算预留与手工对账 |
| [世界](../../app/core/world.py) · [脚本](../../app/core/mock.py) | 谁能看到什么、同轮争用、模拟行动 |
| [控制器](../../app/core/controller.py) · [SQLite 存储](../../app/core/store.py) | 暂停、幂等、请求结算、崩溃恢复 |
| [移动路线](../../app/web/floor.js) · [休息间](../../app/web/lounge.js) · [监控样式](../../app/web/monitor.css) | 共享位置、过门、改道和三路监控。动画独立于实验轮次 |
| [API](../../app/api.py) · [NiceGUI 入口](../../app/__main__.py) · [交互组件](../../app/web/lab.js) | 创建、现场、成员检查、回放、试算 |
| [行政事件](../../app/core/office.py) · [研究台](../../app/web/office-panel.js) · [制度测试](../../tests/test_office.py) | 轮间版本、离岗交接、返聘记忆、工资分账、批注与输入隔离 |
| [协作指令](../../app/core/collaboration.py) · [离线脚本](../../app/core/mock.py) | 单独投递、留言、会议提案及确认 |
| [会议坐姿](../../app/web/meeting-actor.js) · [关节计算](../../app/web/meeting-motion.js) | 头部裁剪、手腕定位、手肘弯曲、纸页和键盘 |
| [导出](../../app/core/export.py) · [归档合并](../../app/merge.py) | 脱敏、盲评、重复与冲突判定 |

## 运行验收

```sh
uv run --frozen ruff check app tests scripts desktop
uv run --frozen ruff format --check app tests scripts desktop
uv run --frozen python -m pytest -q
uv sync --frozen --group browser
uv run --frozen --group browser playwright install chromium
uv run --frozen --group browser python tests/browser_smoke.py
```

浏览器验收会启动临时服务和空数据库，拦截外部浏览器请求。若已有 Chromium，可设置 `AGENT_LAB_CHROMIUM` 为可执行文件路径，省去浏览器下载。可选的 `AGENT_LAB_SHOTS` 指向已建好的截图目录。

检查[Windows 工作流](https://github.com/SLPD-oss/Multi-Agent-plantform/actions/workflows/verify.yml)时，区分源码测试与桌面安装包验收。归档合并命令在[使用指南](usage.md)末尾。

## 桌面版构建

在目标系统使用 `uv sync --frozen --group desktop`，然后依次运行 `uv run --no-sync python desktop/bundle.py` 和 `uv run --no-sync python desktop/package.py`。Windows 构建机还需 Inno Setup 6。Mac 构建机使用 Apple Silicon 和系统签名工具。Windows 会从新建压缩包解压、在临时目录安装并运行一轮本机验收。Mac 制作临时签名并检查归档解压后的签名完整性，应用交由项目负责人在自己的 Mac 上使用、验收。

[桌面入口](../../desktop/launcher.py) 管理启动提示和测试模式，[本机服务](../../app/desktop.py) 管理窗口、线程及退出时结算。普通推送和拉取请求仅在 Windows 运行报告、静态检查、单测和浏览器流程。正式发行时在主分支用 `release: ` 开头的提交，确认方法如下。

1. Windows 同时构建、安装和卸载成品。两项 Windows 任务成功后，发布器上传 ZIP 和 SHA256SUMS.txt。发布器使用 Ubuntu 处理文件，不执行平台应用测试。
2. [Mac 安装包制作](../../.github/workflows/macos.yml) 独立读取本次发行提交。Apple Silicon 仅负责打包和签名，不启动软件。追加上传前核对标签和原提交，同时附 SHA256SUMS-macOS.txt。队列延迟不影响 Windows 使用。常规交付不等候或重复触发 Mac 任务。
3. 对已验收、附件仍有效且未发布的旧构建，先将版本标签固定到原构建提交，并用该标签建立空的发行草稿。在「离线实验室验收」中手动填写原运行编号。仅允许主分支发行推送，要求原运行的 Windows 检查和成品验收均成功。标签所指提交必须与原构建一致，草稿必须尚未公开且无附件。若旧批次有通过的 Mac 包，会一同发布并使用合并校验清单。补发仅上传到草稿。核对 GitHub 上的文件名、摘要和标签指向后再公开。此入口不重新构建，也不覆盖已有标签。

## 更新仓库

1. 阅读[工程约定](../../AGENTS.md)、[设计文档](../README.md)与[最近的交接记录](../../reports/README.md)。关键逻辑写中文审阅注释。
2. 每次更新新建版本目录，同批写更新、修复、代码解释和累计承接四份文档。将当次记录加入报告索引对应分组，更新首页的四份链接。若仅修订资料，保留应用版号和下载地址。
3. 核对暂存文件与本地验收结果。确认没有提交凭据、原始实验库、临时目录或本机构建产物。推送后核对远端提交与检查结果。

```sh
git diff --cached --stat
git diff --cached --check
uv run --frozen python scripts/check_reports.py HEAD --staged
```
