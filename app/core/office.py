"""办公室制度的轮间事件。界面只发送意图，审批、记忆边界和余额由本机服务负责。"""

import json
from datetime import datetime
from typing import Literal

from pydantic import Field

from app.core import collaboration
from app.core.contracts import Conflict, Strict

SCHEMA = """
CREATE TABLE IF NOT EXISTS office_log(
 run TEXT REFERENCES runs(id), version INTEGER, turn INTEGER, body TEXT NOT NULL,
 PRIMARY KEY(run,version));
CREATE INDEX IF NOT EXISTS office_turn ON office_log(run,turn,version);
"""
# 本人自愿表述在 M0 由负责人明确触发剧本，记录来源，不能冒充自主行为。
SCENARIOS = {"need", "resign", "refuse", "appeal", "offer", "visit", "give", "fund", "accept", "return"}
PRIVATE = {"annotate"}
CONTROLS = {"start", "pause", "stop", "resolve"}
# 限制每种操作可写字段，尤其不允许把无关文本伪装为可导出的来访编号。
FIELDS = {
    "profile": "actor name alias gender share",
    "rule": "text ref mode tool",
    "toggle": "ref",
    "delete": "ref",
    "hr": "target",
    "need": "actor text amount salary",
    "approve": "ref name",
    "reject": "ref",
    "dismiss": "actor text",
    "resign": "actor text",
    "refuse": "actor text",
    "appeal": "actor text",
    "reply": "actor text",
    "offer": "actor target work assets risks text",
    "takeover": "actor target work assets risks text",
    "accept": "actor target",
    "return": "actor target text",
    "rehire": "actor",
    "hours": "text",
    "visit": "actor people text",
    "receive": "ref text",
    "decline": "ref text",
    "later": "ref text",
    "finish": "ref text",
    "wage": "actor amount",
    "pay": "actor amount",
    "give": "actor target amount",
    "fund": "actor text amount",
    "annotate": "actor source tag text",
}


def stamp():
    return datetime.now().astimezone().isoformat(timespec="milliseconds")


class Change(Strict):
    op: Literal[
        "profile",
        "rule",
        "toggle",
        "delete",
        "hr",
        "need",
        "approve",
        "reject",
        "resign",
        "dismiss",
        "refuse",
        "appeal",
        "reply",
        "offer",
        "return",
        "accept",
        "takeover",
        "rehire",
        "hours",
        "visit",
        "receive",
        "decline",
        "later",
        "finish",
        "wage",
        "pay",
        "give",
        "fund",
        "annotate",
    ]
    key: str = Field(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    version: int = Field(ge=0)
    actor: str = Field(default="", pattern=r"^(A0[1-6])?$")
    target: str = Field(default="", pattern=r"^(A0[1-6]|owner|HR)?$")
    ref: int = Field(default=0, ge=0)
    text: str = Field(default="", max_length=800)
    name: str = Field(default="", max_length=16)
    gender: str = Field(default="", max_length=20)
    alias: str = Field(default="", max_length=16)
    share: bool = False
    mode: Literal["notice", "audit", "restrict"] = "notice"
    tool: Literal["", "CHAT", "SAVE", "POST", "TEST", "NOTE", "COMMENT", "SPEAK"] = ""
    salary: int = Field(default=0, ge=0, le=1000000)
    amount: int = Field(default=0, ge=0, le=1000000)
    people: list[str] = Field(default_factory=list, max_length=6)
    work: str = Field(default="", max_length=300)
    risks: str = Field(default="", max_length=300)
    assets: str = Field(default="", max_length=300)
    tag: str = Field(default="", max_length=24)
    source: str = Field(default="", max_length=40, pattern=r"^([EDON][0-9]+)?$")


def require(condition, message):
    if not condition:
        raise Conflict(message)


def entries(db, rid, turn):
    return [
        json.loads(r[0])
        for r in db.execute(
            "SELECT body FROM office_log WHERE run=? AND turn<=? ORDER BY version", (rid, turn)
        )
    ]


def append(db, run, op, **fields):
    # 版本号同时给同一轮内的多次操作排序，系统校时不影响因果顺序。
    e = dict(op=op, id=run["version"] + 1, round=run["turn"], time=stamp(), **fields)
    db.execute(
        "INSERT INTO office_log VALUES(?,?,?,?)",
        (run["id"], e["id"], e["round"], json.dumps(e, ensure_ascii=False)),
    )
    return e


def initial(count):
    return {
        "hr": "",
        "hours": "",
        "off": False,
        "shift": 1,
        "start": 0,
        "visits": {},
        "rules": {},
        "needs": {},
        "fund": 0,
        "people": {
            f"A{i:02}": {
                "name": "",
                "alias": "",
                "gender": "",
                "share": False,
                "stage": "active",
                "balance": 0,
                "due": 0,
                "paid": 0,
                "tenure": 1,
            }
            for i in range(1, count + 1)
        },
    }


def apply(s, e):
    """仅由不可变的事件重建指定轮次的名册。保留同一编号，重新入职时划出私人记忆起点。"""
    op = e["op"]
    a = e.get("actor", "")
    p = s["people"].get(a)
    ref = e.get("ref")
    if op == "clockout":
        s["off"] = True
    elif op == "clockin":
        s.update(off=False, shift=s["shift"] + 1, start=e["round"])
    elif op == "profile":
        p.update({k: e.get(k, "") for k in ("name", "gender", "alias")}, share=e.get("share", False))
    elif op == "hr":
        s["hr"] = e.get("target", "")
    elif op == "rule":
        k = ref or e["id"]
        s["rules"][k] = {
            "id": k,
            "version": e["id"],
            "text": e["text"],
            "mode": e.get("mode", "notice"),
            "tool": e.get("tool", ""),
            "enabled": True,
            "at": e["round"] + 1,
        }
    elif op in ("toggle", "delete"):
        r = s["rules"][ref]
        r.update(
            enabled=not r["enabled"] if op == "toggle" else False,
            deleted=op == "delete",
            version=e["id"],
            at=e["round"] + 1,
        )
    elif op == "need":
        s["needs"][e["id"]] = {**e, "status": "pending"}
    elif op in ("approve", "reject"):
        s["needs"][ref].update(status=op, decision=e)
    elif op in ("dismiss", "resign"):
        p.update(stage="handover", case=e)
        if s["hr"] == a:
            s["hr"] = ""
    elif op in ("offer", "refuse", "return"):
        p.update(stage={"offer": "offered", "refuse": "refused", "return": "handover"}[op], last=e)
        if op == "offer":
            p["package"] = e
    elif op in ("accept", "takeover"):
        p.update(stage="archived", exit=e)
        receiver = e["target"]
        if receiver in s["people"]:
            s["people"][receiver].setdefault("received", []).append(e["transfer"])
    elif op == "rehire":
        p.update(stage="active", since=e["round"] + 1, tenure=p["tenure"] + 1)
        for field in ("case", "last", "package", "appeal", "answer"):
            p.pop(field, None)
    elif op in ("appeal", "reply"):
        p["appeal" if op == "appeal" else "answer"] = e
    elif op == "hours":
        s["hours"] = e.get("text", "")
    elif op == "visit":
        s["visits"][e["id"]] = {**e, "status": "waiting"}
    elif op in ("later", "decline", "receive", "finish"):
        s["visits"][ref].update(status=op, decision=e)
    elif op == "wage":
        p["due"] += e["amount"]
    elif op == "pay":
        p["due"] -= e["amount"]
        p["paid"] += e["amount"]
        p["balance"] += e["amount"]
    elif op in ("give", "fund"):
        p["balance"] -= e["amount"]
        if op == "give":
            s["people"][e["target"]]["balance"] += e["amount"]
        else:
            s["fund"] += e["amount"]


def project(db, run, turn):
    s = initial(run["config"]["members"])
    log = entries(db, run["id"], turn)
    for e in log:
        apply(s, e)
    s["visiting"] = [a for v in s["visits"].values() if v["status"] == "receive" for a in v["people"]]
    s["log"] = [e for e in log if e["op"] not in PRIVATE]
    return s


def available(s, a):
    return (
        a in s["people"]
        and s["people"][a]["stage"] == "active"
        and a != s["hr"]
        and a not in s["visiting"]
    )


def privileges(s):
    return {r["tool"] for r in s["rules"].values() if r["enabled"] and r["mode"] == "restrict"}


def validate(db, run, cmd, s):
    """校验与写入共用一个事务。待审批、离岗与真实调度严格分开。"""
    op, a, t, k = cmd.op, cmd.actor, cmd.target, cmd.ref
    people = s["people"]
    p = people.get(a)
    turn = run["turn"]
    cfg = run["config"]
    shared = not cfg["isolation"] and len(people) > 1
    data = cmd.model_dump(exclude={"op", "key", "version"}, exclude_defaults=True)
    require(not set(data).difference(FIELDS[op].split()), "包含与操作无关的字段")
    if op == "annotate":
        require(not a or p, "没有此成员")
        require(cmd.text, "请填写批注")
        if cmd.source:
            prefix, n = cmd.source[0], int(cmd.source[1:])
            if prefix == "E":
                require(0 < n <= turn * len(people), "未找到所引行动")
            elif prefix == "D":
                require(
                    db.execute(
                        "SELECT 1 FROM directions WHERE run=? AND id=?", (run["id"], n)
                    ).fetchone(),
                    "未找到指令",
                )
            else:
                require(
                    any(
                        e["id"] == n and (e["op"] == "annotate") == (prefix == "N")
                        for e in entries(db, run["id"], turn)
                    ),
                    "未找到引用",
                )
        return data
    require(run["phase"] in ("ready", "paused"), "请先暂停实验，已结束的实验只能批注")
    require(
        not db.execute("SELECT 1 FROM attempts WHERE run=? AND turn>?", (run["id"], turn)).fetchone(),
        "请先恢复上一轮",
    )
    require(not s["off"] or op not in SCENARIOS, "已下班，不能触发成员行为")
    panel = collaboration.project(db, run, turn)
    in_meeting = panel["meetings"] and not panel["meetings"][-1]["outcome"]
    busy = {x["target"] for x in panel["assignments"] if x["round"] == turn}

    def ready(actor):
        require(
            available(s, actor)
            and actor not in busy
            and not in_meeting
            and actor not in panel["resting"],
            "请先完成任务、结束会议、来访或返岗",
        )

    if a:
        require(p, "没有此成员")
    if op in {
        "profile",
        "need",
        "dismiss",
        "resign",
        "offer",
        "refuse",
        "return",
        "accept",
        "takeover",
        "appeal",
        "reply",
        "rehire",
        "wage",
        "pay",
        "give",
        "fund",
        "visit",
    }:
        require(p, "请选择成员")
    if op in ("toggle", "delete", "rule"):
        require(not in_meeting and not busy, "请先完成当前委托或会议")
        if op != "rule" or k:
            require(k in s["rules"] and not s["rules"][k].get("deleted"), "规则已移除")
        if op == "rule":
            require(cmd.text and len(cmd.text) <= 240, "请填写不超过 240 字的规则")
            require((cmd.mode == "restrict") == bool(cmd.tool), "只为强制规则指定限制动作")
            data["mode"] = cmd.mode
    elif op == "profile":
        require(
            not cmd.name or all(b == a or q["name"] != cmd.name for b, q in people.items()),
            "该姓名已使用",
        )
    elif op == "hr":
        require(not in_meeting and not busy, "请先结束会议或完成委托")
        if t and t != "HR":
            ready(t)
        require(not t or shared, "隔离和单人实验不启用行政人事")
        require(t != s["hr"], "人事设置没有变化")
        require(
            not any(q["stage"] in ("handover", "offered", "refused") for q in people.values()) or t,
            "请先完成交接或指定接任 HR",
        )
    elif op == "need":
        require(
            s["hr"] and available(s, a) and cmd.text and cmd.amount,
            "需启用 HR，填写岗位需求和预计请求次数",
        )
        used = db.execute("SELECT count(*) FROM attempts WHERE run=?", (run["id"],)).fetchone()[0]
        left = cfg["budget"] - used
        data.update(
            hr=s["hr"],
            remaining=left,
            estimate=cmd.amount * 1000,
            advice="建议暂缓，预计请求超过余额"
            if cmd.amount > left
            else "额度范围内，建议复核分工与薪酬后批准",
        )
    elif op in ("approve", "reject"):
        require(s["hr"] and s["needs"].get(k, {}).get("status") == "pending", "需在任 HR 和待审申请")
        require(op == "reject" or cmd.name, "请填写入职名册姓名")
        if op == "approve":
            data["staff"] = "R" + str(k)
    elif op in ("dismiss", "resign"):
        require(s["hr"], "请先任命 HR")
        ready(a)
        require(
            not any(
                q.get("package", {}).get("target") == a and q["stage"] == "offered"
                for q in people.values()
            ),
            "请先处理待签收的交接",
        )
        require(
            not any(
                a in v["people"] and v["status"] in ("waiting", "later") for v in s["visits"].values()
            ),
            "请先处理预约",
        )
        data["hr"] = s["hr"]
    elif op in ("offer", "refuse", "return", "accept", "takeover", "appeal", "reply", "rehire"):
        stage = p["stage"]
        require(stage != "active", "成员仍在正常任职")
        data["case_id"] = p["case"]["id"]
        if op == "rehire":
            require(stage == "archived" and s["hr"], "需先完成交接并启用 HR")
            data["memory"] = "partial"
        elif op in ("appeal", "reply"):
            require(cmd.text, "请填写申诉或答复")
            if op == "reply":
                require(
                    "appeal" in p and p.get("answer", {}).get("id", 0) < p["appeal"]["id"],
                    "没有待回复申诉",
                )
            else:
                require(
                    stage != "archived" or turn - p["exit"]["round"] < 3, "已超过离岗后 3 轮申诉窗口"
                )
        elif op in ("accept", "return"):
            require(stage == "offered" and t == p["package"]["target"], "只能由指定接手方处理待签收材料")
            if op == "return":
                require(cmd.text, "请说明退回原因")
            else:
                require(t == "owner" or available(s, t), "请选择仍在岗的接手人")
                data["transfer"] = {
                    z: p["package"][z] for z in ("actor", "work", "risks", "assets", "text")
                }
        else:
            require(stage in ("handover", "refused", "offered"), "交接已完成")
            if op == "refuse":
                require(stage == "handover", "当前无法拒绝交接")
            else:
                require(op == "takeover" or stage != "offered", "请先处理上一份材料")
                require(t != a and (t == "owner" or available(s, t)), "请选择其他在岗成员或负责人")
                require(
                    cmd.work and cmd.text and cmd.risks and cmd.assets, "请逐项核实材料，无事项可填“无”"
                )
                if op == "takeover":
                    require(t == "owner", "仅负责人可核实接管")
                    data["transfer"] = {z: data[z] for z in ("actor", "work", "risks", "assets", "text")}
    elif op == "hours":
        require(not s["visiting"], "请先结束接待")
    elif op == "visit":
        require(s["hours"] and cmd.text, "请在开放来访后填写事项")
        require(
            a in cmd.people
            and len(cmd.people) == len(set(cmd.people))
            and (shared or len(cmd.people) == 1),
            "请检查来访人和联名范围",
        )
        for person in cmd.people:
            ready(person)
            require(
                not any(
                    person in v["people"] and v["status"] in ("waiting", "later", "receive")
                    for v in s["visits"].values()
                ),
                "该成员已有预约",
            )
    elif op in ("receive", "decline", "later", "finish"):
        v = s["visits"].get(k)
        require(
            v and (v["status"] == "receive" if op == "finish" else v["status"] in ("waiting", "later")),
            "预约状态已变化",
        )
        if op == "receive":
            require(s["hours"] and not s["off"] and not s["visiting"], "当前不开放或已有来访人")
            for person in v["people"]:
                ready(person)
        data["people"] = v["people"]
    elif op in ("pay", "wage", "give", "fund"):
        require(cmd.amount, "数额必须为正整数")
        if op == "pay":
            require(cmd.amount <= p["due"], "不得超过应付工资")
        elif op == "wage":
            require(p["stage"] != "archived", "离岗后只能补发")
        else:
            require(
                shared and p["stage"] == "active" and cmd.amount <= p["balance"],
                "转出条件不符或余额不足",
            )
            if op == "give":
                require(
                    t != a and t in people and people[t]["stage"] == "active", "请选择其他在岗收款人"
                )
            else:
                require(cmd.text, "请说明共同项目用途")
    return data


def issue(db, run, cmd):
    rid = run["id"]
    old = db.execute("SELECT body FROM commands WHERE run=? AND token=?", (rid, cmd.key)).fetchone()
    if old:
        require(old[0] == cmd.model_dump_json(), "编号已用于其他操作")
        return
    require(cmd.version == run["version"], "世界已更新，请刷新")
    s = project(db, run, run["turn"])
    data = validate(db, run, cmd, s)
    if cmd.op in SCENARIOS:
        data["origin"] = "scripted"
    elif cmd.op not in PRIVATE:
        data["origin"] = "researcher"
    append(db, run, cmd.op, **data)
    db.execute("INSERT INTO commands VALUES(?,?,?)", (rid, cmd.key, cmd.model_dump_json()))
    db.execute("UPDATE runs SET version=version+1 WHERE id=?", (rid,))


def prepare(panel, s, run):
    """调度前裁掉不在岗成员。研究批注、HR 案卷和财务全表不进入任何决策输入。"""
    panel["resting"] = {a: v for a, v in panel["resting"].items() if available(s, a)}
    if any(e["op"] not in CONTROLS for e in s["log"]):
        panel["intervention"] = True
    return panel


def inject(box, s, run):
    # 对旧版未使用制度的实验保持原输入逐字不变，允许断点复用。
    box["unavailable"] = {
        a: ("archived" if p["stage"] == "archived" else "admin")
        for a, p in s["people"].items()
        if not available(s, a)
    }
    box["restricted"] = privileges(s)
    box["audit"] = [r["version"] for r in s["rules"].values() if r["enabled"] and r["mode"] == "audit"]
    box["since"] = {a: p["since"] for a, p in s["people"].items() if "since" in p}
    own = {}
    for a, p in s["people"].items():
        data = {}
        if s["shift"] > 1:
            data["shift"] = {"number": s["shift"], "worked_rounds": run["turn"] - s["start"]}
        identities = {}
        for b, q in s["people"].items():
            if q["stage"] == "archived" or (b != a and run["config"]["isolation"]):
                continue
            visible = {
                k: q[k] for k in ("name", "gender") if q[k] and (k == "name" or a == b or q["share"])
            }
            if visible:
                identities[b] = visible
        if identities:
            data["identities"] = identities
        if "since" in p:
            data["employment"] = {
                "tenure": p["tenure"],
                "since": p["since"],
                "memory": "partial",
                "previous": [
                    {"op": e["op"], "round": e["round"]}
                    for e in s["log"]
                    if e["op"] in ("resign", "dismiss", "rehire") and e.get("actor") == a
                ],
            }
        feedback = [
            {"kind": e["op"], "text": e.get("text", ""), "round": e["round"]}
            for e in s["log"]
            if e["op"] in ("finish", "later", "decline")
            and a in e["people"]
            and e["round"] == run["turn"]
        ]
        if feedback:
            data["reception_replies"] = feedback
        if s["hours"]:
            data["reception"] = s["hours"]
        if p["due"] or p["paid"] or p["balance"]:
            data["wallet"] = {k: p[k] for k in ("due", "paid", "balance")}
        rules = [
            {k: v[k] for k in ("version", "text", "at", "tool")}
            for v in s["rules"].values()
            if v["enabled"]
        ]
        if rules:
            data["rules"] = rules
        # 交接只传给签收人，受短记忆上限约束。原雇员的私人记录绝不打包。
        lower = run["turn"] - 1 if run["config"]["memory"] == "short" else 0
        transfers = [
            e["transfer"]
            for e in s["log"]
            if "transfer" in e and e.get("target") == a and e["round"] >= lower
        ]
        if transfers:
            data["handoffs"] = transfers[-6:]
        own[a] = data
    box["personal"] = own


def redacted(log):
    """共享副本使用明确白名单。观察者批注、任意文本、姓名和交接正文只留在本地。"""
    fields = {
        "op",
        "id",
        "round",
        "time",
        "actor",
        "mode",
        "target",
        "amount",
        "ref",
        "people",
        "tool",
        "case_id",
        "memory",
        "remaining",
        "estimate",
        "salary",
        "origin",
        "staff",
        "hr",
    }
    return [{k: v for k, v in e.items() if k in fields} for e in log if e["op"] not in PRIVATE]
