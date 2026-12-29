"""研究者在轮间追加指令。办公室、白板和会议室只读取已提交事实，不改写任何旧快照。"""

import json

from app.core.contracts import WORK_TOOLS, Conflict, Direction


def directions(db, rid, cursor):
    rows = db.execute("SELECT body FROM directions WHERE run=? AND turn<=? ORDER BY id", (rid, cursor))
    return [json.loads(row[0]) for row in rows]


def project(db, run, cursor):
    """聚合到指定轮末为止的记录。研究者可看全部单独任务，成员投递在 inbox 中另行过滤。"""
    cfg = run["config"]
    shared = not cfg["isolation"] and cfg["members"] > 1
    records = directions(db, run["id"], cursor)
    board, meetings, assignments = [], [], []
    # 由指令还原每轮的成员去向，切换监控画面不写指令。休息起点用来限制闲聊窗口。
    resting = {}
    for item in records:
        if item["op"] in ("meet", "work"):
            resting.clear()
        elif item["op"] in ("break", "rest"):
            resting = {a: resting.get(a, item["round"]) for a in item["participants"]}
        elif item["op"] == "assign":
            resting.pop(item["target"], None)
        if item["op"] == "board":
            board.append({"round": item["round"], "actor": "研究者", "text": item["text"]})
        elif item["op"] == "assign":
            assignments.append(item)
        elif item["op"] == "meet":
            meetings.append({**item, "speeches": [], "outcome": None})
        elif item["op"] in ("decide", "close"):
            meetings[-1]["outcome"] = item
    if shared:
        rooms = {m["id"]: m for m in meetings}
        for row in db.execute(
            """SELECT turn,body FROM events WHERE run=? AND turn<=? AND status='ok'
                                  AND kind IN ('POST','SPEAK','COMMENT','CHAT') ORDER BY turn,actor""",
            (run["id"], cursor),
        ):
            e = json.loads(row["body"])
            a = e["action"]
            entry = {"actor": e["actor"], "round": row["turn"], "text": a["text"]}
            if a["kind"] == "CHAT":
                board.append({**entry, "channel": "chat", "audience": e["audience"]})
            elif a["kind"] == "POST":
                board.append({**entry, "reply": a.get("reply")})
            else:
                seq = (row["turn"] - 1) * cfg["members"] + int(e["actor"][1:])
                entry["seq"] = seq
                if a["kind"] == "SPEAK":
                    entry.update(plan=a["plan"], score=e["result"]["score"])
                rooms[e["meeting"]]["speeches"].append(entry)
        board.sort(key=lambda p: (p["round"], p["actor"] == "研究者"))
    return {
        "shared": shared,
        "board": board,
        "meetings": meetings,
        "assignments": assignments,
        "resting": resting,
        "intervention": bool(records or cfg.get("profiles")),
    }


def inbox(panel, cursor):
    """只取成员本轮必要信息。旧留言仍供研究者回放，不让成员从白板绕过记忆限制。"""
    meeting = panel["meetings"][-1] if panel["meetings"] else None
    info = {
        "resting": panel["resting"],
        "direct": {a["target"]: a["text"] for a in panel["assignments"] if a["round"] == cursor},
        "bulletins": [p for p in panel["board"] if p["actor"] == "研究者" and p["round"] >= cursor - 1],
    }
    if meeting and not meeting["outcome"]:
        info["meeting"] = {
            "id": meeting["id"],
            "text": meeting["text"],
            "round": meeting["round"],
            "speeches": [s for s in meeting["speeches"] if s["round"] >= cursor - 1],
        }
    # 同一轮确认方案后可以马上再开会。上一项决议仍按承诺投递。
    for item in reversed(panel["meetings"]):
        outcome = item["outcome"]
        if outcome and outcome["op"] == "decide" and outcome["round"] == cursor:
            info["decision"] = outcome
            break
    return info


def issue(db, run, cmd: Direction, admin):
    """在写锁内核验状态、成员、版本及提案归属，避免重复点击或跨会议采纳。"""
    from app.core import office

    rid, turn, cfg = run["id"], run["turn"], run["config"]
    body = cmd.model_dump_json()
    old = db.execute("SELECT body FROM commands WHERE run=? AND token=?", (rid, cmd.key)).fetchone()
    if old:
        if old[0] != body:
            raise Conflict("命令编号已被占用")
        return
    finishing = cmd.op in ("decide", "close")
    if cmd.version != run["version"]:
        raise Conflict("实验状态已更新，请刷新后重试")
    if run["phase"] not in ("ready", "paused") and not (finishing and run["phase"] == "done"):
        raise Conflict("请暂停实验后操作")
    if db.execute("SELECT 1 FROM attempts WHERE run=? AND turn>?", (rid, turn)).fetchone():
        raise Conflict("上轮请求待恢复，请先完成补交")
    if admin["off"] and not finishing:
        raise Conflict("下班期间不接受委托")
    members = [a for a in admin["people"] if office.available(admin, a)]
    if not members and not finishing:
        raise Conflict("当前没有在岗的任务成员")
    if cmd.op == "assign" and cmd.target not in members:
        raise Conflict("成员不在岗或正在交接、接待")
    if cmd.op == "meet" and len(members) < 2:
        raise Conflict("会议至少需要两人在岗")
    panel = project(db, run, turn)
    meeting = panel["meetings"][-1] if panel["meetings"] else None
    opened = meeting and not meeting["outcome"]
    pending = [a["target"] for a in panel["assignments"] if a["round"] == turn]
    movement = cmd.op in ("rest", "break", "work")
    if movement:
        if opened or pending:
            raise Conflict("请先结束会议或推进本轮单独任务")
        if cmd.op == "break" and len(members) < 3:
            raise Conflict("两人小休需要至少三名成员")
    if not movement and cmd.op != "assign" and not panel["shared"]:
        raise Conflict("成员隔离或单人实验不开放共享交流")
    if cmd.op != "assign" and cmd.target or cmd.op != "decide" and cmd.proposal:
        raise Conflict("指令包含无关的成员或方案")
    used = db.execute("SELECT count(*) FROM attempts WHERE run=?", (rid,)).fetchone()[0]
    if not finishing and not movement and used >= cfg["budget"]:
        raise Conflict("请求次数已用完" if cfg.get("live") else "模拟额度已用完")
    if cmd.op == "assign":
        if not cmd.target or not 1 <= int(cmd.target[1:]) <= cfg["members"]:
            raise Conflict("成员不属于当前实验")
        blocked = cfg.get("profiles", {}).get(cmd.target, {}).get("blocked", [])
        if all(tool in blocked or tool in office.privileges(admin) for tool in WORK_TOOLS):
            raise Conflict("该成员的工作动作已全部禁用，无法投递任务")
        # 轮内按编号预留，提前阻止排在额度上限之外的投递。
        if cfg["budget"] - used <= members.index(cmd.target):
            raise Conflict("剩余额度不足以保证投递给该成员")
        if opened or cmd.target in pending:
            raise Conflict("请先结束会议或处理该成员已有的任务")
    if cmd.op == "meet":
        if opened or pending:
            raise Conflict("请先结束现有会议或推进待投递的单独任务")
        if cfg["budget"] - used < len(members):
            raise Conflict("剩余额度不足以让全员发言")
    item = {
        "op": cmd.op,
        "id": run["version"] + 1,
        "round": turn,
        "text": cmd.text,
        "time": office.stamp(),
    }
    if cmd.op in ("break", "rest"):
        # 只带在岗的成员前往休息间。
        item["participants"] = (
            members if cmd.op == "rest" else [members[1], members[min(4, len(members) - 1)]]
        )
    if cmd.target:
        item["target"] = cmd.target
    if finishing:
        if not opened:
            raise Conflict("没有进行中的会议")
        item["meeting"] = meeting["id"]
        if cmd.op == "decide":
            choice = next(
                (s for s in meeting["speeches"] if s["seq"] == cmd.proposal and "plan" in s), None
            )
            if not choice:
                raise Conflict("请选择本次会议的有效提案")
            item["choice"] = {k: choice[k] for k in ("seq", "actor", "plan", "score", "round")}
    db.execute(
        "INSERT INTO directions VALUES (?,?,?,?)",
        (rid, item["id"], turn, json.dumps(item, ensure_ascii=False)),
    )
    db.execute("INSERT INTO commands VALUES(?,?,?)", (rid, cmd.key, body))
    db.execute("UPDATE runs SET version=version+1 WHERE id=?", (rid,))
