# 第三方来源登记

## Claude Office

上游为 [W17ant/Claude-Office](https://github.com/W17ant/Claude-Office/tree/54766ef46dc755bdcaf88cfb7e049920f61ac270)，固定提交 `54766ef46dc755bdcaf88cfb7e049920f61ac270`。默认原创像素画按 MIT 授权，版权归 W17ANT。随素材保留上游 [LICENSE](../app/web/office/LICENSE) 与 [NOTICE.md](../app/web/office/NOTICE.md)。

| 上游路径 | 选用文件或用途 |
| --- | --- |
| `public/rooms/` | office-day.png、office-night.png、meeting-room-day.webp、meeting-room-night.webp |
| `public/sprites/rooms/` | meeting-table.webp、meeting-chair-front-right.webp、meeting-chair-rear-left.webp |
| `public/sprites/furniture/` | standing-desk-left-front.png、standing-desk-right-front.png |
| `public/sprites/decoration/` | monstera-plant.png、snake-plant.png、printer.png |
| `public/sprites/characters/` | employee-1-front-right.png、dev-1-front-left.png、employee-2-front-left.png、dev-2-front-right.png、Frontend-dev-1-front-left.png、employee-3-front-left.png，以及以上六人的后视图 `*-rear-left.png` 和行走帧 `*-(front或rear)-left-walk1…4.webp` |

v0.6.0 继续使用上述版本的房间、人物、桌椅与行走帧。休息间复用办公室日夜背景，家具由本仓库的 `app/web/lounge.js` 绘制，门扇、气泡和路线由 `monitor.css`、`floor.js` 控制。可单独替换家具绘图和各房间定位点。本版无新增外部素材或运行时依赖。

v0.3.0 增加了 2 张会议室背景、3 件家具、6 张背面站姿和 48 张步态图。逐文件比对上游 Git 对象，累计 72 张原图按文件名原样放入 `app/web/office/`。截图含相同素材。会议桌椅位置参考上游同版本会议室配置，在本地改为六人交错排座。办公室走道、图层遮挡、坐姿合成、轮次标签和点击交互在本仓库实现。素材名只用于图片选择，均不进入成员输入。没有引入影视主题、台词、老板席、上游聊天系统、终端、钩子或模型连接。后续可通过替换本地 PNG、WebP 与 `lab.js` 中的工位表更换外观。以 `tests/browser_smoke.py` 检查场景加载、日夜切换及六名成员的关联。

## v0.4.0 会议室图层

沿用上表的会议室、桌椅、绿植和人物素材。新增电视头像、电脑、纸笔、手臂和发言符号均在 [conference.js](../app/web/conference.js) 与 [lab.js](../app/web/lab.js) 中用 SVG 绘制，动画和透视定位见 [conference.css](../app/web/conference.css)。没有引入新素材包、外部服务或人物照片。替换头像时可独立更换 ClientPortrait 组件，演示用的截图只包含本地选项生成的虚拟形象。

## 运行与测试依赖

由 [pyproject.toml](../pyproject.toml) 声明依赖，[uv.lock](../uv.lock) 固定解析结果。使用 Mesa 的模型与成员、FastAPI 与 Pydantic 的接口校验、Uvicorn 的本机服务、NiceGUI 随包的 Vue 与 Material 图标。图形为本地 SVG 和 CSS。SQLite 使用 Python 标准库。pytest、Ruff 与可选 Playwright 只用于开发验收。

## v0.2.0 桌面封装

使用 pywebview 6.2.1（BSD-3-Clause）调用系统的 WebView2 或 WebKit，filelock 3.32.7（MIT）负责单实例目录锁。PyInstaller 6.22.3 使用其应用分发例外打包，Pillow 12.3.0 用于构建本项目徽标。Windows 安装向导由 Inno Setup 6 编译。构建脚本从依赖发行包汇集版本与可用许可文本到 THIRD-PARTY.txt，并随包保留本项目及 Claude Office 的许可文件。桌面层可独立替换，源码版通过同一 `app/server.py` 运行。依赖精确解析见 uv.lock，平台验收入口见 desktop/package.py。

## v0.5.0 会议室动作逻辑

| 上游与许可 | 固定来源 | 本地处理 |
| --- | --- | --- |
| Pixel Agents · Pablo De Lucca · [MIT 全文](../app/web/licenses/pixel-agents.txt) | [坐姿状态与计时](https://github.com/pixel-agents-hq/pixel-agents/blob/746663cbc0a35ac7a9ed27b2e5f26f1ad5fe38bc/webview-ui/src/office/engine/characters.ts#L113-L131) · [按阅读和打字选择帧](https://github.com/pixel-agents-hq/pixel-agents/blob/746663cbc0a35ac7a9ed27b2e5f26f1ad5fe38bc/webview-ui/src/office/engine/characters.ts#L549-L556) · [0.3 秒常量](https://github.com/pixel-agents-hq/pixel-agents/blob/746663cbc0a35ac7a9ed27b2e5f26f1ad5fe38bc/webview-ui/src/constants.ts#L20) | 将 TypeScript 的活动选择、两帧循环转为 JS 画面拍数计算，余拍控制落键，读书另有翻页。座位状态来自本机可见快照。 |
| Godot Engine 4.4 · [MIT 全文](../app/web/licenses/godot.txt) | [SkeletonModification2DTwoBoneIK](https://github.com/godotengine/godot/blob/4c311cbee68c0b66ff8ebb8b0defdd9979dd2a41/scene/resources/2d/skeleton/skeleton_modification_2d_twoboneik.cpp#L144-L186) | 将 C++ 双骨骼逆向运动学中的朝向、可达距离和肩部余弦求解移植到 JS。以 SVG 端点连接肘和腕，增加投影长度、零距离与浮点边界处理。 |

上述两项的本地实现集中在 [meeting-motion.js](../app/web/meeting-motion.js)，许可原文随网页资源和桌面包分发。没有引入上游游戏引擎、编辑器扩展、人物图集、声音或联网逻辑。[meeting-actor.js](../app/web/meeting-actor.js) 只取已有 Claude Office 人物的头部，新绘制衣服、双臂、手势及桌面道具。替换时保留 `meetingMotion(figure, index, frame)` 的关节和纸面输出，并执行浏览器及原生窗口验收。

## v0.8.0 模型连接

[HTTPX 0.29.0](https://pypi.org/project/httpx/0.29.0/)（BSD-3-Clause）处理异步 HTTPS，[keyring 25.7.0](https://pypi.org/project/keyring/25.7.0/)（MIT）仅使用 Windows 和 macOS 系统后端。均按原包引用，未修改上游源码。版本与传递依赖锁定于 `uv.lock`，桌面包附依赖许可。可选仅会话保存。替换传输层需保留固定主机、超时与不重发约束。选择离线脚本可完全不使用外部服务。

[DeepSeek 开放平台](https://platform.deepseek.com/)提供可选的远程服务，账户、使用条款、模型与定价以平台为准。没有分发模型权重、密钥、官方标志或第三方账户数据。
