# Agent Lab 0.7.0 代码解释报告

## 从一个按钮到一个可恢复事件

1. [lab.js](../../app/web/lab.js) 管理当前实验、历史游标和镜头。[office-panel.js](../../app/web/office-panel.js) 负责研究台的分栏表单、引用、检索与输入预览。每次操作附带实验版本和一次性命令编号。Vue 以纯文本显示自由输入。场景里的 SVG 由固定图形函数生成。
2. [api.py](../../app/api.py) 新增本机制度命令与记事本查询。前者调用 [Store.issue](../../app/core/store.py)，后者从同一个读事务中取得动作、委托和行政事件。原始记录仅供研究者在本机查看。
3. [office.py](../../app/core/office.py) 的 Change 约束数据类型。FIELDS 限定每类操作可用的字段。issue 在写锁内核对命令编号和版本，validate 检查在岗情况、接收对象、余额及材料。append 写入带时区的时间、轮次和版本，apply 按原顺序重建名册与账本。相同请求重试不会重复发薪或审批。
4. Store.snapshot 先按轮取回会议、工位和名册。prepare 去掉不在岗的休息者。inject 只构造成员获准看到的资料。研究批注、其他人的个人钱包、行政申请和昵称不得投递。原始案卷不复制给接手人。交接单仅投递给签收人，按记忆窗口取最近六份。
5. [world.py](../../app/core/world.py) 的 Member.tools 在生成视图和验收时共用限制。返聘时按新起始轮次截断私人笔记，去掉初始私人备忘及旧回执，保留任职事件类型、原对照限制和获准的工作档案。记录模式只把规则版本附到实际请求的研究事件上。
6. [controller.py](../../app/core/controller.py) 中 collect 跳过离岗、行政、交接及接待成员。clockout 先停止新轮次，进入网关前复核是否下班。未发送的预留可撤回，已发出的继续结算。关机恢复时复用当轮已保存的班次输入。clockin 恢复班次，用户自行选择推进速度。
7. [floor.js](../../app/web/floor.js) 通过房门、在途和室外状态完成上下班。人事工位与交接席共用同一画面，额外 HR 用独立路线，单独计入房间人数。[lounge.js](../../app/web/lounge.js) 绘制行政区家具。
8. [export.py](../../app/core/export.py) 在原 ZIP 的 config.json 中附上已过滤的制度事件。office.redacted 使用允许字段清单，scrub 屏蔽成员输入和动作中的敏感文本。盲评表只保留样本、方案和空白评分栏。

## 核对入口

[制度测试](../../tests/test_office.py) 覆盖拒绝、签收、归档、返聘记忆、人员隔离、重复审批、转账、下班与恢复。[浏览器验收](../../tests/browser_smoke.py) 的 check_office 直接操作客户端控件。运行命令、安装与回退方式见[承接文档](handover.md)。M0 不包含任何大模型密钥、训练或付费接口。
