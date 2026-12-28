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

v0.3.0 增加了 2 张会议室背景、3 件家具、6 张背面站姿和 48 张步态图。逐文件比对上游 Git 对象，累计 72 张原图按文件名原样放入 `app/web/office/`。截图含相同素材。会议桌椅位置参考上游同版本会议室配置，在本地改为六人交错排座。办公室走道、图层遮挡、坐姿合成、轮次标签和点击交互在本仓库实现。素材名只用于图片选择，均不进入成员输入。没有引入影视主题、台词、老板席、上游聊天系统、终端、钩子或模型连接。后续可通过替换本地 PNG、WebP 与 `lab.js` 中的工位表更换外观。以 `tests/browser_smoke.py` 检查场景加载、日夜切换及六名成员的关联。

## v0.4.0 会议室图层

沿用上表的会议室、桌椅、绿植和人物素材。新增电视头像、电脑、纸笔、手臂和发言符号均在 [conference.js](../app/web/conference.js) 与 [lab.js](../app/web/lab.js) 中用 SVG 绘制，动画和透视定位见 [conference.css](../app/web/conference.css)。没有引入新素材包、外部服务或人物照片。替换头像时可独立更换 ClientPortrait 组件，演示用的截图只包含本地选项生成的虚拟形象。

## 运行与测试依赖

由 [pyproject.toml](../pyproject.toml) 声明依赖，[uv.lock](../uv.lock) 固定解析结果。使用 Mesa 的模型与成员、FastAPI 与 Pydantic 的接口校验、Uvicorn 的本机服务、NiceGUI 随包的 Vue 与 Material 图标。图形为本地 SVG 和 CSS。SQLite 使用 Python 标准库。pytest、Ruff 与可选 Playwright 只用于开发验收。

## v0.2.0 桌面封装

使用 pywebview 6.2.1（BSD-3-Clause）调用系统的 WebView2 或 WebKit，filelock 3.32.7（MIT）负责单实例目录锁。PyInstaller 6.22.3 使用其应用分发例外打包，Pillow 12.3.0 用于构建本项目徽标。Windows 安装向导由 Inno Setup 6 编译。构建脚本从依赖发行包汇集版本与可用许可文本到 THIRD-PARTY.txt，并随包保留本项目及 Claude Office 的许可文件。桌面层可独立替换，源码版通过同一 `app/server.py` 运行。依赖精确解析见 uv.lock，平台验收入口见 desktop/package.py。
