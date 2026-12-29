# Agent Lab 0.6.0 代码解释报告

## 一次两人小休如何到达画面

1. [lab.js](../../app/web/lab.js) 的 `issue('break')` 随指令发送版本号和唯一键。[collaboration.py](../../app/core/collaboration.py) 的 `issue` 在原写事务中检查重复、状态、冲突、待投递任务和人数，写入参与者名单。六人实验选择 A02 与 A05，三至四人选择 A02 与最后一人。
2. `project` 按轮次和指令顺序重建 `resting`，值是休息起始轮。重复休息保留起点。个人交办移除一人，返岗或开会清空。未结束的会议优先于工作去向。单纯读取历史不发命令。
3. `syncFloor` 按成员编号生成目的地数组。[floor.js](../../app/web/floor.js) 用 0、1、2 表示办公室、会议室、休息间，3 表示途中。`dispatch` 只改目标和出发时间。`advance` 按最长 1/60 秒分步，`tick` 沿折线路程增减，`pose` 计算面向、深度、步幅和入座状态，`door` 决定门扇开度。成员进出采用同一路线，返程允许半路转身。
4. `paintFloor` 为每人生成一份绘制数据。镜头只显示所属成员。`switchRoom` 不下发指令，也不重置路线。桌椅和房间独立于人物。只有到达会议座位才启用原双臂与道具渲染。[lounge.js](../../app/web/lounge.js) 的 `restFurniture` 只返回固定的本地几何图形。留言、职业和任务继续通过文本绑定显示。

## 一次行动如何受到约束

- [contracts.py](../../app/core/contracts.py) 在 Config 上校验成员编号、字段长度、动作名称和交流范围。Profile 的职业与禁用动作分开。创建对照实验只提交新配置，旧运行不接受配置覆盖。
- [world.py](../../app/core/world.py) 的 `Member.tools` 先限定工作、会议或休息动作，再扣除个人禁用项。`Member.view` 只加入本人资料、允许公开的职业和本人可读的消息。休息时题面置空。返岗的首轮可唤醒事件调度。[controller.py](../../app/core/controller.py) 在预留前跳过没有工具的成员。没有请求与主动等待分别记录。
- [mock.py](../../app/core/mock.py) 生成离线示例。`World._validate` 再核验权限和方案，`step` 整轮提交。CHAT 保存听众，COMMENT 只关联会议，SPEAK 须通过场景验算。决议只能选择本次会议中包含方案的成功记录。
- [store.py](../../app/core/store.py) 在准备旧版快照时保留会议原工具列表，账本的一致性校验继续生效。[export.py](../../app/core/export.py) 隐藏新增自由文本，导出结构化的动作、轮次、配置和干预标记。私人内容仍在本机原库中。

## 验证入口

运行 `uv run --frozen --group browser python -m pytest -q tests/test_collaboration.py` 检查权限、恢复、听众、导出和采纳边界。安装 Chromium 后运行 `uv run --frozen --group browser python tests/browser_smoke.py`，其中 `check_routes` 直接加载应用的路线模块并逐帧断言，`exercise` 负责完整界面流程。动画时钟不会写入实验轮次。
