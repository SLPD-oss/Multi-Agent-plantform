# Agent Lab 0.4.0 代码解释报告

**甲方形象与会议室表演** · [历史提交 02b2fb2](https://github.com/SLPD-oss/Multi-Agent-plantform/tree/02b2fb28ea1ec5c655af8883ad7532d3ca1428bd) · [当期更新](update.md) · [当期问题](fixes.md)

> 这份文档在 0.5.0 根据历史源码和当期记录补写。下文的操作及验收口径对应 0.4.0，未重新执行该版的全套验收。

### 外观数据如何独立保存

`app/appearance.py` 将预设选项校验后写入临时文件，再替换本机偏好。无效内容回退，避免影响实验加载。`app/web/conference.js` 的 ClientPortrait 同时用于编辑器和电视，预览草稿与已保存外观分开。

### 会议室绘制路径

在这一提交中，`lab.js` 的 `playMeeting()` 从已提交提案确定发言人，`meetingPose()` 决定朝向与活动。人物仍使用站姿原图，独立 DeskItem 图层画书本、电脑、手和袖口。两层时序不同，能解释后续视频中垂臂与伸手并存的现象。回查请使用该版本源码，后续已替换这一绘法。
