"""真实请求单独记账。外部调用不占 SQLite 写锁，先预留整轮，再逐笔派发和结算。"""

import json
from decimal import Decimal
from uuid import uuid4

from app.core.contracts import Conflict
from app.core.office import stamp

SCHEMA = """
CREATE TABLE IF NOT EXISTS cost(
 request TEXT PRIMARY KEY REFERENCES attempts(request) ON DELETE CASCADE,
 reserved TEXT NOT NULL, sent TEXT, model TEXT, provider_id TEXT,
 input INTEGER, output INTEGER, hit INTEGER, miss INTEGER,
 estimate TEXT, actual TEXT, verified TEXT
);
"""
QUERY = """SELECT a.request,a.turn,a.actor,a.status,a.elapsed_ms,c.reserved,c.sent,c.model,c.provider_id,
         c.input,c.output,c.hit,c.miss,c.estimate,c.actual,c.verified
         FROM attempts a JOIN cost c ON a.request=c.request WHERE a.run=?"""


def rows(db, rid):
    return [dict(r) for r in db.execute(QUERY + " ORDER BY a.turn,a.actor", (rid,))]


def report(db, rid):
    items = rows(db, rid)

    def total(k):
        values = [Decimal(i[k]) for i in items if i[k] is not None]
        return format(sum(values), "f") if values else None

    return {
        "items": items,
        "estimated": total("estimate"),
        "verified": total("actual"),
        "unknown": sum(
            i["actual"] is None and i["estimate"] is None and i["status"] not in ("pending", "reserved")
            for i in items
        ),
        "inflight": sum(i["status"] in ("pending", "reserved") for i in items),
    }


def reserve_amount(body, cfg):
    # 按 UTF-8 字节量、协议余量与最大输出预留。它是本地保护阈值，不是供应商的资金冻结。
    upper = sum(len(m["content"].encode()) for m in body["messages"]) + 512
    return (
        upper * max(Decimal(cfg.hit), Decimal(cfg.miss)) + cfg.max_tokens * Decimal(cfg.output)
    ) / 1_000_000


def reserve(store, rid, cfg, views, bodies, balance):
    """一笔事务检查次数与金额，整轮不足时不创建任何新请求。重启复用已结算响应。"""
    with store.db(True) as db:
        run = store._run(db, rid)
        if run["phase"] not in ("running", "stepping"):
            raise Conflict("派发前已暂停")
        turn = run["turn"] + 1
        past = rows(db, rid)
        used = Decimal(0)
        for item in past:
            charge = item["actual"] if item["actual"] is not None else item["estimate"]
            if charge is None:
                raise Conflict("存在待核对账单")
            used += Decimal(charge)
        saved = {
            r["actor"]: dict(r)
            for r in db.execute("SELECT * FROM attempts WHERE run=? AND turn=?", (rid, turn))
        }
        if any(a not in views or json.loads(r["view"]) != views[a] for a, r in saved.items()):
            raise Conflict("恢复时成员输入发生变化，已暂停")
        estimates = {a: reserve_amount(body, cfg) for a, body in bodies.items() if a not in saved}
        if len(past) + len(estimates) > run["config"]["budget"]:
            raise Conflict("剩余请求次数不足以完成整轮，本轮未新增请求。")
        if estimates and sum(estimates.values()) > min(Decimal(cfg.cap) - used, balance):
            raise Conflict("本轮预留超过剩余预算或账户余额，本轮未新增请求。")
        for a, money in estimates.items():
            key = uuid4().hex
            db.execute(
                """INSERT INTO attempts(run,turn,actor,request,view,status)
                       VALUES(?,?,?,?,?,'reserved')""",
                (rid, turn, a, key, json.dumps(views[a], ensure_ascii=False)),
            )
            db.execute("INSERT INTO cost(request,reserved) VALUES(?,?)", (key, format(money, "f")))
            saved[a] = {"request": key, "status": "reserved"}
        return saved


def start(store, rid, request):
    """同一事件循环内，进入网关前最后一道检查。暂停或下班只退掉从未发出的预留。"""
    with store.db(True) as db:
        if store._run(db, rid)["phase"] not in ("stepping", "running"):
            return False
        changed = db.execute(
            "UPDATE attempts SET status='pending' WHERE run=? AND request=? AND status='reserved'",
            (rid, request),
        )
        if changed.rowcount != 1:
            raise Conflict("请勿重复派发")
        db.execute("UPDATE cost SET sent=? WHERE request=?", (stamp(), request))
        return True


def settle(store, request, status, action, info, elapsed):
    with store.db(True) as db:
        changed = db.execute(
            """UPDATE attempts SET status=?,response=?,elapsed_ms=?,units=1
                              WHERE request=? AND status='pending'""",
            (status, json.dumps(action, ensure_ascii=False), elapsed, request),
        )
        if changed.rowcount != 1:
            raise Conflict("该请求已经结算")
        fields = ("provider_id", "model", "input", "output", "hit", "miss", "estimate")
        db.execute(
            """UPDATE cost SET provider_id=?,model=?,input=?,output=?,hit=?,miss=?,estimate=?
                      WHERE request=?""",
            (*(info.get(k) for k in fields), request),
        )


def recover(db):
    # reserved 从未交给网络。pending 可能已扣款，保留原记录等待人工匹配账单。
    db.execute("DELETE FROM attempts WHERE status='reserved'")
    db.execute(
        """UPDATE runs SET phase='review', fault='有未确认费用，请在模型与用量逐笔核对'
                WHERE fault IS NOT ? AND id IN (SELECT a.run FROM attempts a JOIN cost c ON c.request=a.request
                WHERE c.estimate IS NULL AND c.actual IS NULL)""",
        (FINAL_REVIEW,),
    )


def reconcile(store, rid, cmd):
    """只接受研究者匹配过的正式金额，不根据账户余额差额反推，也不覆盖估算。"""
    with store.db(True) as db:
        run = store._run(db, rid)
        cfg = run["config"].get("live")
        if (
            not cfg
            or cmd.currency != cfg["currency"]
            or run["version"] != cmd.version
            or run["phase"] not in ("paused", "done", "review")
        ):
            raise Conflict("请暂停后核对实验、版本及账单币种。")
        row = db.execute(QUERY + " AND a.request=?", (rid, cmd.request)).fetchone()
        if not row or row["actual"] is not None or not row["sent"]:
            raise Conflict("请求不存在、尚未发出或已经核对。")
        db.execute(
            "UPDATE cost SET actual=?,verified=? WHERE request=?", (cmd.actual, stamp(), cmd.request)
        )
        db.execute(
            "UPDATE attempts SET units=1,status='lost' WHERE request=? AND status='pending'",
            (cmd.request,),
        )
        phase = run["phase"]
        if phase == "review" and not report(db, rid)["unknown"] and not report(db, rid)["inflight"]:
            phase = (
                "done"
                if run["turn"] >= run["config"]["limit"] or run["fault"] == FINAL_REVIEW
                else "paused"
            )
        db.execute(
            "UPDATE runs SET phase=?,version=version+1,fault=? WHERE id=?",
            (phase, run["fault"] if phase == "review" else None, rid),
        )


FINAL_REVIEW = "实验已结束，仍有费用待逐笔核对"
