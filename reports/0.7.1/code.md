# Agent Lab 0.7.1 代码解释报告

1. [floor.js](../../app/web/floor.js) 的 hrSeat 和 hrChairs 保存百分比位置。Floor 根据房间目标移动，5 表示 HR，7 表示交接成员。进入 7 时寻找空位，把序号存入 slot。routeIndex 仅为交接室选择座位路线，其他房间仍按成员编号选路。pose 返回坐姿、朝向和长椅标记。初次加载按现有人数建座，途中不会因镜头切换重新排位。
2. [lounge.js](../../app/web/lounge.js) 的 restFurniture 用同一投影绘制地毯、柜子和长椅。输入为区域和坐标，输出仅含本地几何图形的 SVG。hrDesk 表示办公桌，hrBack 表示长椅靠背。分层让人物处在椅面与靠背之间。
3. [lab.js](../../app/web/lab.js) 与 [office.css](../../app/web/office.css) 复用既有办公椅素材，分别控制空椅、已入座成员、HR 和桌子遮挡。人物仍能点击，家具不接收鼠标事件。画面变化不提交人事命令。
4. [browser_smoke.py](../../tests/browser_smoke.py) 的 check_routes 在页面中调用实际 Floor，反算桌面两条轴，逐帧检查脚点、位置和朝向。check_office 在真实交接场景核对两人坐姿及空椅隐藏。复现命令见[更新报告](update.md)。
