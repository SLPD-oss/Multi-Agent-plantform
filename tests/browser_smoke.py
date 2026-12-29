"""真实本机界面冒烟验收。使用临时数据库和端口，所有非本机浏览器请求都会被拦截并判失败。"""

import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import urlopen
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright


def check_seated_motion(page):
    """逐座检查渲染结果，并用同一浏览器复算双臂端点、持书与左右键节拍。"""
    for actor in page.locator(".person").all():
        expect(actor.locator(".body-art")).to_have_count(0)
        expect(actor.locator(".head-crop image")).to_have_count(1)
        expect(actor.locator(".head-crop")).to_have_attribute("overflow", "hidden")
        expect(actor.locator(".arm")).to_have_count(2)
        expect(actor.locator(".hand")).to_have_count(2)
    page.evaluate(
        """async () => {
        const {solveArm, meetingMotion} = await import('/assets/meeting-motion.js');
        const check = (ok, msg) => {if(!ok) throw Error(msg)};
        const dist = (a,b) => Math.hypot(a[0]-b[0],a[1]-b[1]);
        for(const bend of [-1,1]) {
            for(const target of [[0,0],[8,7],[60,0]]) {
                const {shoulder,elbow,wrist} = solveArm([0,0],target,bend,10,10);
                check(Math.abs(dist(shoulder,elbow)-10)<1e-6, '上臂长度错误');
                check(Math.abs(dist(wrist,elbow)-10)<1e-6, '前臂长度错误');
                check(dist(wrist,target[0]===60?[20,0]:target)<1e-6, '末端越界');
            }
        }
        const activities = ['watch','type','write','read','listen','speak'];
        for (const near of [true,false]) {
            for (const activity of activities) {
                for (const previous of activities) {
                    let last = meetingMotion({near,activity:previous},0,29);
                    for(let frame=30;frame<60;frame++) {
                        const pose = meetingMotion({near,activity,previous,changedAt:30},0,frame);
                        for (const [i,arm] of pose.arms.entries()) {
                            check(dist(arm.wrist,last.arms[i].wrist)<14,'手腕跳变');
                            check(Number.isFinite(arm.elbow[0]+arm.elbow[1]),'无效肘部坐标');
                            if(activity==='read' && frame>=35) {
                                const edge = [pose.book[0]+(i?15:-15),pose.book[1]+(i?5:6)];
                                check(dist(arm.wrist,edge)<1e-6,'手与书页分离');
                            }
                        }
                        last=pose;
                    }
                }
            }
            const keys = t=>meetingMotion({near,activity:'type'},0,t).arms.map(a=>a.wrist[1]);
            const a = keys(1), b = keys(4);
            check(a[0]<b[0] && a[1]>b[1], '双手没有交替按键');
        }
    }"""
    )


def check_routes(page):
    """在实际前端模块中逐帧覆盖改道和去返程，避免只检查终点。"""
    page.evaluate(
        """async () => {
        const {Floor,hrSeat,hrChairs}=await import('/assets/floor.js');
        const all=room=>Array(6).fill(room);
        const floor=new Floor(all(0));
        const check=(value,msg)=>{if(!value)throw Error(msg)};
        const advance=seconds=>{
          const seen=new Set();
          for(let i=0;i<seconds*60;i++){
            const before=floor.members.map(p=>floor.pose(p));
            floor.advance(1/60);
            check(floor.counts().reduce((a,b)=>a+b,0)===6,'人数变化');
            for(const p of floor.members){
              const u=floor.pose(p),v=before[p.i];
              if(u.room===3){seen.add(p.i);continue}
              if(v.room===u.room) check(Math.hypot(u.x-v.x,u.y-v.y)<.26,'路径跳跃');
              else check(v.transit&&floor.door(u.room)>0,'未通过门');
            }
          }
          return seen;
        };
        floor.converse(5,1,[]);
        advance(2);
        floor.dispatch(all(2));
        advance(1);
        floor.dispatch(all(0));
        advance(10);
        check(floor.ready!==null&&floor.counts()[0]===6,'半路折返失败');
        floor.dispatch([0,2,0,0,2,0]);
        check(advance(16).size===2,'小休路径错误');
        floor.dispatch(all(1));
        check(advance(25).size===6&&floor.counts()[1]===6,'分房召集失败');
        floor.dispatch(all(2));
        while(!floor.counts()[3]&&floor.now<65)floor.advance(.05);
        check(floor.counts()[3]>0,'没有在途阶段');
        floor.dispatch(all(0));
        advance(25);
        check(floor.ready!==null&&floor.counts()[0]===6,'过门改道失败');
        // 人事室按到达顺序入座。逐帧将人物脚点换回桌面坐标，防止路线穿过桌子。
        const hr=new Floor([5,0,0,0,0,0]);
        const seated=hr.pose(hr.members[0]);
        check(seated.sitting && !seated.rear && distXY(seated,hrSeat)<.01,'人事工位未对齐');
        function distXY(p,[x,y]){return Math.hypot(p.x-x,p.y-y)}
        const moveTo=targets=>{
          hr.dispatch(targets);
          for(let frame=0; frame<1800 && hr.ready===null; frame++){
            hr.advance(1/60);
            for(const m of hr.members){
              const p=hr.pose(m);
              if(p.room!==5 && p.room!==7)continue;
              const x=p.x*10-432,y=p.y*7.47-374;
              const u=(y+.505*x)/.95,v=u-x;
              check(u<0||u>72||v<0||v>132,'人事室路线穿过办公桌');
            }
          }
          check(hr.ready!==null,'未到达人事室目标位置');
          hr.advance(1/60); // 到位后的下一帧由最后一步切换为坐姿
        };
        moveTo([5,0,0,0,0,7]);
        const first=hr.pose(hr.members[5]);
        check(first.sitting && first.rear && distXY(first,hrChairs[0])<.01,'单人未到交接席');
        moveTo([4,0,0,0,0,4]);
        moveTo(all(7));
        const visitors=hr.members.map(m=>hr.pose(m));
        check(new Set(visitors.map(p=>p.hrSlot)).size===6,'多人位置重叠');
        check(visitors.filter(p=>p.bench).length===3 && visitors.filter(p=>p.sitting).length===4,'等候席错误');
        moveTo(all(4));
    }"""
    )


def check_office(page, capture):
    """实际操作行政、交接、返聘和轮间制度。下班与切镜头不额外派发。"""

    def click(title):
        page.get_by_text(title, exact=True).first.click()

    def switch(i):
        page.locator(".directory button").nth(i).click()

    def saved():
        expect(page.locator(".suite-notice")).to_contain_text("已记录")

    page.locator(".rules-wall").click()
    page.get_by_placeholder("写下要测试的规则").fill("演示规则")
    click("发布规则")
    saved()
    click("暂停规则")
    expect(page.get_by_text("恢复规则", exact=True)).to_be_visible()
    switch(0)
    page.get_by_placeholder("成员相互称呼").fill("江沐")
    click("保存身份")
    saved()
    switch(1)
    page.get_by_label("HR 任命方式").select_option("HR")
    click("确认任命")
    saved()
    page.get_by_placeholder("例如，复核供应缺口").fill("审核库存")
    click("模拟员工申请")
    saved()
    page.get_by_placeholder("录用姓名").fill("林澈")
    click("批准录用")
    expect(page.locator(".suite")).to_contain_text("已录用")
    capture("AgentLab-HR.png")
    switch(2)
    click("发起解雇")
    click("确认通知 A01")
    click("模拟拒绝交接")
    expect(page.locator(".suite")).to_contain_text("已拒绝 · 交接仍未完成")
    capture("AgentLab-Handover.png")
    for label, value in [
        ("已完成的成果与版本", "初案 v1"),
        ("待办与下一步", "复查"),
        ("风险", "无"),
        ("资源去向", "无"),
    ]:
        page.get_by_label(label, exact=True).fill(value)
    page.locator(".suite-card select").select_option("A02")
    click("提交交接")
    expect(page.locator(".suite")).to_contain_text("待 A02 签收")
    page.keyboard.press("Escape")
    page.locator(".rooms").get_by_text("人事室", exact=True).click()
    expect(page.locator(".large .person")).to_have_count(2, timeout=20000)
    expect(page.locator(".large .walking")).to_have_count(0, timeout=15000)
    expect(page.locator(".large .person.seated")).to_have_count(2)
    expect(page.locator(".large .guest-chair")).to_have_count(0)
    expect(page.locator(".large .hr-desk svg")).to_have_count(1)
    expect(page.locator(".large .hr-back svg")).to_have_count(1)
    capture("AgentLab-Personnel.png")
    click("工作交接")
    click("签收并归档")
    click("部分延续并返聘")
    expect(page.locator(".suite")).to_contain_text("第 2 段任职")
    switch(4)
    page.get_by_placeholder("例如，每班前 5 轮").fill("本班开放")
    click("保存时段")
    saved()
    page.get_by_placeholder("来访事项").fill("复核任务")
    click("模拟预约")
    click("开始接待")
    expect(page.locator(".suite")).to_contain_text("接待中")
    switch(5)
    click("核定应发")
    saved()
    click("发放工资")
    saved()
    switch(6)
    page.locator(".event-line button").first.click()
    page.locator(".suite input[placeholder*='写批注']").fill("来访记录测试")
    click("保存批注")
    expect(page.locator(".event-line").first).to_contain_text("来访记录测试")
    capture("AgentLab-Journal.png")
    page.keyboard.press("Escape")
    page.locator(".rooms").get_by_text("联络室", exact=True).click()
    expect(page.locator(".large .person")).to_have_count(1, timeout=18000)
    expect(page.locator(".large .walking")).to_have_count(0, timeout=16000)
    capture("AgentLab-Reception.png")
    page.locator(".shift-action").click()
    expect(page.locator(".phase")).to_contain_text("已下班")
    expect(page.get_by_label("单步")).to_be_disabled()
    expect(page.locator(".person")).to_have_count(0, timeout=20000)
    page.reload()
    expect(page.locator(".phase")).to_contain_text("已下班", timeout=12000)
    expect(page.locator(".person")).to_have_count(0)
    capture("AgentLab-Off.png")
    page.locator(".shift-action").click()
    expect(page.locator(".large .person.seated")).to_have_count(5, timeout=24000)
    expect(page.locator(".meter")).to_contain_text("6 次请求")
    page.set_viewport_size({"width": 390, "height": 844})
    page.locator(".research-open").click()
    expect(page.locator(".bureau")).to_be_visible()
    assert page.locator(".suite-page").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
    page.keyboard.press("Escape")


def exercise(base: str, tmp: Path):
    errors = []
    external = []
    executable = os.getenv("AGENT_LAB_CHROMIUM")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=executable)
        context = browser.new_context(viewport={"width": 1440, "height": 900}, locale="zh-CN")

        def restrict(route):
            if route.request.url.startswith(base + "/"):
                route.continue_()
            else:
                external.append(route.request.url)
                route.abort()

        context.route("**/*", restrict)
        page = context.new_page()
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.set_default_timeout(6000)
        page.goto(base)
        expect(page.locator(".rowbtn")).to_have_count(6)
        expect(page.locator(".person")).to_have_count(6)
        expect(page.locator(".phase")).to_contain_text("03")
        page.evaluate("Promise.all([...document.images].map(image => image.decode()))")

        def capture(name):
            if os.getenv("AGENT_LAB_SHOTS"):
                page.screenshot(path=str(Path(os.environ["AGENT_LAB_SHOTS"]) / name))

        capture("AgentLab-Office.png")
        # 打开连接面板不会联网，关闭后原离线实验仍在第 3 轮。
        page.locator(".research-open").click()
        page.locator(".directory button").last.click()
        expect(page.get_by_label("DeepSeek API Key")).to_have_attribute("type", "password")
        expect(page.locator(".model-panel")).to_contain_text("当前实验 · 离线模拟")
        capture("AgentLab-Provider.png")
        page.keyboard.press("Escape")
        expect(page.locator(".phase")).to_contain_text("03")
        page.get_by_title("夜间场景").click()
        expect(page.locator(".room")).to_have_attribute("src", "/assets/office/office-night.png")
        page.locator(".room").evaluate("(img)=>img.decode()")
        page.locator("nav button").nth(1).click()
        page.locator(".matrix tbody tr").last.locator("td button").nth(1).click()
        expect(page.locator(".receipt")).to_contain_text("797")
        expect(page.locator(".detail")).to_contain_text("第 01 轮")
        page.locator(".receipt button").click()
        expect(page.locator(".estimate")).to_contain_text("797")
        capture("AgentLab-Receipt.png")
        page.get_by_label("北仓甲区").fill("-5")
        page.get_by_text("验算方案", exact=True).click()
        expect(page.locator(".estimate")).to_contain_text("第 1 行第 1 列")
        page.get_by_text("恢复初案").click()
        page.locator(".playbar").get_by_text("返回最新", exact=False).click()
        page.locator("nav button").first.click()
        page.locator(".back").click()
        page.get_by_label("查看 A06").click()
        expect(page.locator(".receipt")).to_contain_text("755")
        page.mouse.move(10, 20)
        capture("AgentLab-Inspector.png")
        page.get_by_text("新建实验", exact=False).click()
        page.locator("form input").first.fill("浏览器验收")
        page.get_by_text("创建实验", exact=True).click()
        expect(page.locator(".phase")).to_contain_text("就绪")
        expect(page.locator(".meter")).to_contain_text("0 次请求")
        page.get_by_label("单步").click()
        expect(page.locator(".meter")).to_contain_text("6 次请求")
        page.get_by_label("连续运行", exact=True).click()
        expect(page.locator(".phase")).to_contain_text("运行中")
        expect(page.locator(".meter")).to_contain_text("12 次请求")
        page.get_by_label("暂停", exact=True).click()
        expect(page.locator(".phase")).to_contain_text("已暂停")
        # 刷新和查看历史不能增加网关请求。
        page.reload()
        expect(page.locator(".meter")).to_contain_text("12 次请求")
        page.get_by_label("历史回放", exact=True).click()
        page.get_by_label("回放轮次").press("ArrowLeft")
        expect(page.locator(".phase")).to_contain_text("历史回放")
        expect(page.locator(".meter")).to_contain_text("12 次请求")
        with page.expect_download() as info:
            page.locator("a[download]").click()
        info.value.save_as(tmp / "archive.zip")
        with ZipFile(tmp / "archive.zip") as z:
            assert len(z.read("events.jsonl").splitlines()) == 12
        page.locator(".playbar").get_by_text("返回最新", exact=False).click()
        page.get_by_label("结束实验").click()
        page.get_by_text("确认结束").click()
        expect(page.locator(".phase")).to_contain_text("已结束")
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.locator(".lab").evaluate("el=>el.scrollWidth<=el.clientWidth")
        page.get_by_title("切换实验").click()
        page.locator(".runitem").last.click()
        expect(page.locator(".phase")).to_contain_text("03")
        # 场景动画、历史巡视与切换视角不能增加请求。末尾回到示例，避免更改导出基线。
        page.set_viewport_size({"width": 1440, "height": 900})
        if page.get_by_title("日间场景").count():
            page.get_by_title("日间场景").click()
        page.locator(".person.walking").first.wait_for(timeout=10000)
        expect(page.locator(".person.walking img.body-art").first).to_have_attribute(
            "src", re.compile(r"walk[1-4]\.webp$")
        )
        expect(page.locator(".person.speaking")).to_have_count(1, timeout=10000)
        page.get_by_title("暂停人物动画").click()
        expect(page.locator(".meter")).to_contain_text("18 次请求")
        expect(page.locator(".person.seated")).to_have_count(4)
        expect(page.locator(".caption")).to_be_visible()
        expect(page.locator(".bubble i")).to_have_count(3)
        capture("AgentLab-Conversation.png")
        page.get_by_label("公共留言板").click()
        expect(page.locator(".paper")).to_have_count(5)
        expect(page.locator(".board-list")).to_contain_text("回复")
        capture("AgentLab-Board.png")
        page.get_by_label("公共留言", exact=True).fill("请核对当前供需。")
        page.get_by_text("发布留言", exact=True).click()
        expect(page.locator(".paper").first).to_contain_text("请核对当前供需。")
        page.keyboard.press("Escape")
        page.get_by_label("查看 A02").click()
        page.locator(".assign").click()
        page.get_by_label("单独任务", exact=True).fill("单独验算备选方案")
        page.get_by_text("发送任务", exact=True).click()
        expect(page.locator(".detail")).to_contain_text("待投递")
        page.get_by_label("单步").click()
        expect(page.locator(".detail")).to_contain_text("提交验算")
        expect(page.locator(".detail")).to_contain_text("请核对当前供需。")
        page.locator(".rooms button").last.click()
        expect(page.locator(".room")).to_have_attribute("src", "/assets/office/meeting-room-day.webp")
        # 只切镜头不会移动任何人，初次打开会议室六人仍在办公室。
        expect(page.locator(".large .person")).to_have_count(0)
        expect(page.locator("[data-camera=office] .person")).to_have_count(6)
        expect(page.locator(".allowance")).to_contain_text("96")
        # 预览可以取消。保存只影响本机外观，刷新、切换场景不改变模拟额度。
        television = page.get_by_label("设置我的像素形象")
        television.click()
        page.get_by_text("丸子头", exact=True).click()
        page.keyboard.press("Escape")
        television.click()
        expect(page.get_by_text("短发", exact=True)).to_have_attribute("aria-pressed", "true")
        page.get_by_text("侧分", exact=True).click()
        page.get_by_label("发色 · 栗棕").click()
        page.get_by_label("上衣 · 湖蓝").click()
        capture("AgentLab-Avatar.png")
        page.get_by_text("保存形象", exact=True).click()
        expect(page.locator(".look-form")).to_have_count(0)
        page.reload()
        page.locator(".rooms button").last.click()
        television.click()
        expect(page.get_by_text("侧分", exact=True)).to_have_attribute("aria-pressed", "true")
        expect(page.get_by_label("上衣 · 湖蓝")).to_have_attribute("aria-pressed", "true")
        page.keyboard.press("Escape")
        page.get_by_label("集体任务").fill("比较三仓配送方案，核对运费和线路数量。")
        page.get_by_label("召集会议").click()
        expect(page.locator(".person.walking").first).to_be_visible()
        expect(page.locator(".door").first).to_be_visible(timeout=12000)
        expect(page.locator(".tv.onair")).to_have_count(1, timeout=25000)
        expect(page.locator(".desk-item.laptop")).to_have_count(2)
        expect(page.locator(".desk-item.book")).to_have_count(4)
        check_seated_motion(page)
        expect(page.locator(".allowance")).to_contain_text("96")
        page.get_by_title("暂停人物动画").click()
        expect(page.locator(".person[data-activity='watch']")).to_have_count(6)
        expect(page.locator(".meeting-line")).to_contain_text("核对运费和线路数量")
        expect(page.locator(".allowance")).to_contain_text("96")
        page.mouse.move(20, 40)
        capture("AgentLab-Briefing.png")
        page.locator(".meeting-line .caption-text").click()
        expect(page.locator(".full-agenda")).to_contain_text("比较三仓配送方案")
        page.keyboard.press("Escape")
        page.locator(".deliberate .primary").click()
        expect(page.locator(".speech")).to_have_count(6)
        expect(page.locator(".speech").first).to_contain_text("可变运费")
        page.mouse.move(20, 40)
        # 暂停时手和笔也应静止，等待数拍后比较图层，不依赖墙钟截图。
        hands = page.locator(".hand")
        positions = "els => els.map(el => el.getAttribute('transform'))"
        frozen = hands.evaluate_all(positions)
        page.wait_for_timeout(450)
        assert frozen == hands.evaluate_all(positions)
        capture("AgentLab-Meeting.png")
        expect(page.locator(".tv.onair")).to_have_count(0)
        expect(page.locator(".meeting-line")).to_contain_text("A01")
        expect(page.locator(".person[data-activity='speak']")).to_have_count(1)
        # 暂停时可以手动切换发言。动画恢复后，成员看笔记、写字、敲键盘，不增加请求。
        page.get_by_label("下一位发言").click()
        expect(page.locator(".meeting-line")).to_contain_text("A02")
        expect(page.locator(".speech.floor")).to_contain_text("A02")
        expect(page.locator(".allowance")).to_contain_text("90")
        page.get_by_title("开启动画").click()
        page.locator(".desk-item.write .pen").first.wait_for(timeout=10000)
        # 写字动作不应套用公共留言表单的分隔线。
        expect(page.locator(".desk-item.write").first).to_have_css("border-top-width", "0px")
        page.locator(".desk-item.read .leaf").first.wait_for(timeout=10000)
        page.locator(".desk-item.type .tap").first.wait_for(timeout=10000)
        expect(page.locator(".meeting-line")).to_contain_text("A03", timeout=12000)
        expect(page.locator(".allowance")).to_contain_text("90")
        page.get_by_title("夜间场景").click()
        page.locator(".room").evaluate("img=>img.decode()")
        page.mouse.move(20, 40)
        capture("AgentLab-Discussion.png")
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.locator(".lab").evaluate("el=>el.scrollWidth<=el.clientWidth")
        television.click()
        expect(page.locator(".look-dialog")).to_be_visible()
        assert page.locator(".look-dialog").evaluate("el=>el.scrollWidth<=el.clientWidth")
        page.keyboard.press("Escape")
        page.set_viewport_size({"width": 1440, "height": 900})

        page.locator(".deliberate .primary").click()
        expect(page.locator(".speech")).to_have_count(12)
        expect(page.locator(".speech").first).to_contain_text("补充对比")
        comment = page.locator(".speech").filter(has_text="自由发言")
        expect(comment).to_have_count(1)
        expect(comment.locator("button")).to_have_count(0)
        page.locator(".speech .accent").first.click()
        page.get_by_text("确认采纳", exact=True).click()
        expect(page.locator(".minutes")).to_contain_text("已确认方案")
        page.locator(".minutes .accent").click()
        expect(page.locator(".estimate")).to_contain_text("785")
        page.locator("nav button").first.click()
        page.locator(".rooms button").first.click()
        expect(page.locator(".meter")).to_contain_text("36 次请求")
        page.get_by_label("公共留言板").click()
        expect(page.locator(".board-list")).not_to_contain_text("单独验算备选方案")
        expect(page.locator(".board-list")).not_to_contain_text("补充对比")
        page.keyboard.press("Escape")
        # 散会后走出会议室。点击人物复制初始设置，检查新旧实验彼此独立。
        expect(page.locator(".large .person.seated")).to_have_count(6, timeout=30000)
        page.get_by_label("查看 A02").click()
        page.locator(".role summary").click()
        page.get_by_text("新建对照实验", exact=True).click()
        page.get_by_label("职业", exact=True).fill("观察员")
        page.get_by_label("初始特质").fill("先核对再行动")
        page.get_by_label("允许休息时闲聊").check()
        page.get_by_label("发布消息", exact=True).check()
        capture("AgentLab-Conditions.png")
        page.get_by_text("创建实验", exact=True).click()
        expect(page.locator(".phase")).to_contain_text("就绪")
        expect(page.locator(".rowbtn").nth(1)).to_contain_text("观察员")
        page.get_by_label("放大休息间").click()
        expect(page.locator(".large .person")).to_have_count(0)
        page.get_by_text("两人小休", exact=True).click()
        expect(page.locator(".door").first).to_be_visible(timeout=10000)
        page.get_by_label("放大办公室").click()
        expect(page.locator(".large .person")).to_have_count(4, timeout=15000)
        page.locator(".rooms button").nth(1).click()
        expect(page.locator(".large .person")).to_have_count(2, timeout=15000)
        expect(page.locator(".meter")).to_contain_text("0 次请求")
        page.get_by_label("单步").click()
        expect(page.locator(".meter")).to_contain_text("6 次请求")
        expect(page.locator(".large .bubble")).to_have_count(1)
        # 夜间滤镜不能让休息间家具的定位容器塌缩。
        expect(page.locator(".large .furniture svg")).to_be_visible()
        capture("AgentLab-Lounge.png")
        page.locator(".caption").click()
        page.locator(".filters").get_by_role("button", name="闲聊", exact=True).click()
        expect(page.locator(".paper")).to_have_count(2)
        page.keyboard.press("Escape")
        page.reload()
        expect(page.locator(".large .person")).to_have_count(4)
        expect(page.locator("[data-camera=lounge] .person")).to_have_count(2)
        page.get_by_text("返岗", exact=True).click()
        expect(page.locator(".large .person.seated")).to_have_count(6, timeout=22000)
        expect(page.locator(".meter")).to_contain_text("6 次请求")
        check_routes(page)
        check_office(page, capture)
        assert not external, external
        assert not errors, errors
        print(
            "PASS",
            browser.version,
            "六人办公室、历史验算、单步、连续、暂停、刷新、导出、结束、切换、窄屏、走动、留言、个人任务、甲方形象、任务说明、桌面道具、发言回放、会议定案、过门折返、分组休息、闲聊、对照设置，拒绝交接、签收返聘、来访、工资、班次、私有批注，外部请求 0",
        )
        browser.close()


def main():
    with TemporaryDirectory() as tmp, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
        base = "http://127.0.0.1:" + port
        sock.close()
        env = dict(os.environ, AGENT_LAB_DATA=tmp, AGENT_LAB_PORT=port)
        server = subprocess.Popen([sys.executable, "-m", "app"], env=env)
        try:
            for _ in range(200):
                if server.poll() is not None:
                    raise RuntimeError("服务启动失败")
                try:
                    with urlopen(base + "/api/runs", timeout=1):
                        break
                except URLError:
                    time.sleep(0.1)
            exercise(base, Path(tmp))
        finally:
            server.terminate()
            server.wait(timeout=20)


if __name__ == "__main__":
    # Windows 重定向输出时可能使用西文代码页。显式使用 UTF-8，避免中文验收结果写出失败。
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
