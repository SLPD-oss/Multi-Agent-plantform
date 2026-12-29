"""单机 SQLite 存储。请求账本先独立落盘，事件和世界快照再整轮提交。"""

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from app import __version__
from app.core import billing, collaboration, office
from app.core.contracts import Command, Config, Conflict, Direction
from app.core.world import initial_state
from app.scenarios import scene_for

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs(
 id TEXT PRIMARY KEY, config TEXT NOT NULL, phase TEXT NOT NULL, turn INTEGER DEFAULT 0,
 version INTEGER DEFAULT 0, fault TEXT
);
CREATE TABLE IF NOT EXISTS directions(
 run TEXT REFERENCES runs(id), id INTEGER, turn INTEGER, body TEXT, PRIMARY KEY(run,id)
);
CREATE TABLE IF NOT EXISTS faults(
 run TEXT REFERENCES runs(id), turn INTEGER, code TEXT
);
CREATE TABLE IF NOT EXISTS commands(
 run TEXT REFERENCES runs(id), token TEXT, body TEXT, PRIMARY KEY(run,token)
);
CREATE TABLE IF NOT EXISTS frames(
 run TEXT REFERENCES runs(id), turn INTEGER, state TEXT NOT NULL, PRIMARY KEY(run,turn)
);
CREATE TABLE IF NOT EXISTS attempts(
 run TEXT REFERENCES runs(id), turn INTEGER, actor TEXT, request TEXT UNIQUE,
 view TEXT NOT NULL, status TEXT NOT NULL, response TEXT, elapsed_ms INTEGER,
 units INTEGER, PRIMARY KEY(run,turn,actor)
);
CREATE TABLE IF NOT EXISTS events(
 run TEXT REFERENCES runs(id), turn INTEGER, actor TEXT, status TEXT, kind TEXT,
 request TEXT UNIQUE REFERENCES attempts(request), body TEXT NOT NULL, PRIMARY KEY(run,turn,actor)
);
"""


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


class Store:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.db(write=True) as db:
            db.executescript(SCHEMA + office.SCHEMA + billing.SCHEMA)
            # 进程退出后不自动续跑；在途请求不能假定免费，也不能自动重发。
            db.execute("""INSERT INTO faults SELECT id,turn+1,'interrupted' FROM runs
                          WHERE phase IN ('running','stepping','pausing','stopping')""")
            db.execute("""UPDATE runs SET phase='paused',version=version+1
                          WHERE phase IN ('running','stepping','pausing','stopping')""")
            db.execute("""UPDATE runs SET phase='review',fault='发现未结算请求，请手动核对'
                          WHERE id IN (SELECT run FROM attempts WHERE status='pending')""")
            billing.recover(db)

    @contextmanager
    def db(self, write=False):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            # 写入者在读预算之前先取得锁，保证并发时最后一份额度只能取走一次。
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            with db:
                yield db
        finally:
            db.close()

    def create(self, cfg: Config):
        scene = scene_for(cfg.case)
        task = scene.task()
        # 题面与初案回执也随快照冻结。回放、导出均不需要再次调用验算工具。
        state = initial_state()
        state["created_with"] = __version__
        initial = scene.check(task["initial"])
        state.update(task=task, initial=initial, initial_score=scene.score(initial))
        rid = uuid4().hex
        with self.db(True) as db:
            db.execute(
                "INSERT INTO runs(id,config,phase) VALUES(?,?,'ready')", (rid, cfg.model_dump_json())
            )
            db.execute("INSERT INTO frames VALUES(?,0,?)", (rid, encode(state)))
        return rid

    @staticmethod
    def _run(db, rid):
        row = db.execute("SELECT * FROM runs WHERE id=?", (rid,)).fetchone()
        if not row:
            raise KeyError("找不到实验")
        return {**row, "config": json.loads(row["config"])}

    def runs(self):
        with self.db() as db:
            return [
                {
                    "id": r["id"],
                    "title": json.loads(r["config"])["title"],
                    "turn": r["turn"],
                    "phase": r["phase"],
                }
                for r in db.execute("SELECT * FROM runs ORDER BY rowid DESC")
            ]

    def head(self, rid):
        with self.db() as db:
            return self._run(db, rid)

    @staticmethod
    def frame(db, rid, turn):
        row = db.execute("SELECT state FROM frames WHERE run=? AND turn=?", (rid, turn)).fetchone()
        if not row:
            raise KeyError("此轮尚未提交")
        return json.loads(row[0])

    def issue(self, rid, cmd: Direction | office.Change):
        with self.db(True) as db:
            run = self._run(db, rid)
            if isinstance(cmd, office.Change):
                office.issue(db, run, cmd)
            else:
                collaboration.issue(db, run, cmd, office.project(db, run, run["turn"]))
            return self._run(db, rid)

    def snapshot(self, rid, *, prepare=False):
        with self.db() as db:
            run = self._run(db, rid)
            frame = self.frame(db, rid, run["turn"])
            if prepare:
                panel = collaboration.project(db, run, run["turn"])
                s = office.project(db, run, run["turn"])
                frame["_inbox"] = collaboration.inbox(office.prepare(panel, s, run), run["turn"])
                office.inject(frame["_inbox"], s, run)
                # 中断后跨班补交，沿用已冻结的那一轮班次，下一轮才接收新班次信息。
                prior = db.execute(
                    "SELECT view FROM attempts WHERE run=? AND turn=? LIMIT 1", (rid, run["turn"] + 1)
                ).fetchone()
                if prior:
                    shift = json.loads(prior[0]).get("shift")
                    for view in frame["_inbox"]["personal"].values():
                        if shift is not None:
                            view["shift"] = shift
                        else:
                            view.pop("shift", None)
                # 0.5 及更早实验不改变既有会议动作集合，确保中断后仍能复用原账本。
                if "profiles" not in run["config"]:
                    frame["_inbox"]["legacy_meeting"] = True
            return run, frame

    def command(self, rid, cmd: Command, busy: bool):
        with self.db(True) as db:
            run = self._run(db, rid)
            old = db.execute(
                "SELECT body FROM commands WHERE run=? AND token=?", (rid, cmd.key)
            ).fetchone()
            if old:
                previous = json.loads(old[0])
                previous.setdefault("paid", False)
                if previous != cmd.model_dump():
                    raise Conflict("同一命令编号不能用于不同操作")
                return False
            if cmd.version != run["version"]:
                raise Conflict("世界版本已更新，请刷新后重试")
            phase = run["phase"]
            s = office.project(db, run, run["turn"])
            if cmd.op == "clockout" and phase in (
                "ready",
                "paused",
                "running",
                "stepping",
                "pausing",
                "review",
            ):
                office.require(not s["off"], "已经下班")
                # 先关新派发，正在结算的整轮继续提交。班次独立保存，重启不会自动上班。
                if phase != "review":
                    phase = "pausing" if busy else "paused"
                office.append(db, run, "clockout")
            elif cmd.op == "clockin" and phase in ("ready", "paused"):
                office.require(s["off"], "已经上班")
                office.append(db, run, "clockin")
            elif cmd.op in ("step", "start") and phase in ("ready", "paused"):
                office.require(not s["off"], "请先上班")
                # 一台机器同时只能推进一个世界，暂停后可切换；历史查询不占用运行位。
                if db.execute(
                    """SELECT 1 FROM runs WHERE id<>? AND
                              phase IN ('running','stepping','pausing','stopping')""",
                    (rid,),
                ).fetchone():
                    raise Conflict("另一实验正在运行，请先暂停")
                phase = "stepping" if cmd.op == "step" else "running"
            elif cmd.op == "pause" and phase == "running":
                phase = "pausing" if busy else "paused"
            elif cmd.op == "stop" and phase in ("ready", "paused", "running", "stepping", "pausing"):
                phase = "stopping" if busy else "done"
            elif cmd.op == "resolve" and phase == "review":
                office.require(not run["config"].get("live"), "真实费用必须逐笔核对")
                # M0 只有模拟网关。研究者确认后，每笔未知请求按一单位结清并记为缺失。
                db.execute(
                    "UPDATE attempts SET status='lost',units=1 WHERE run=? AND status='pending'", (rid,)
                )
                phase = "paused"
            else:
                raise Conflict("当前状态不接受此操作")
            if cmd.op in ("pause", "start", "stop", "resolve"):
                office.append(db, run, cmd.op)
            db.execute("INSERT INTO commands VALUES(?,?,?)", (rid, cmd.key, cmd.model_dump_json()))
            db.execute(
                "UPDATE runs SET phase=?,version=version+1,fault=? WHERE id=?",
                (phase, run["fault"] if cmd.op in ("clockout", "clockin") else None, rid),
            )
            return True

    def reserve(self, rid, turn, actor, view):
        """返回已有结果或新预留。已派发但结果未知时，整轮转入人工核对。"""
        with self.db(True) as db:
            run = self._run(db, rid)
            if run["turn"] != turn - 1 or run["phase"] not in ("running", "stepping"):
                raise Conflict("预留请求时世界已变化")
            row = db.execute(
                "SELECT * FROM attempts WHERE run=? AND turn=? AND actor=?", (rid, turn, actor)
            ).fetchone()
            if row:
                if row["status"] == "pending" or json.loads(row["view"]) != view:
                    raise Conflict("请求待核对或输入已变化")
                return dict(row)
            used = db.execute("SELECT COUNT(*) FROM attempts WHERE run=?", (rid,)).fetchone()[0]
            if used >= run["config"]["budget"]:
                return None
            req = uuid4().hex
            db.execute(
                """INSERT INTO attempts(run,turn,actor,request,view,status)
                          VALUES(?,?,?,?,?,'pending')""",
                (rid, turn, actor, req, encode(view)),
            )
            return {"request": req, "status": "new"}

    def withdraw_if_off(self, rid, request):
        """仅在网关尚未进入、且本次确属新预留时调用。取消未派发项，不冲销在途费用。"""
        with self.db(True) as db:
            run = self._run(db, rid)
            if run["phase"] == "pausing" and office.project(db, run, run["turn"])["off"]:
                removed = db.execute(
                    "DELETE FROM attempts WHERE run=? AND request=? AND status='pending'", (rid, request)
                )
                office.require(removed.rowcount == 1, "无法取消已派发请求")
                return True
            return False

    def settle(self, request, status, response, elapsed_ms):
        with self.db(True) as db:
            updated = db.execute(
                """UPDATE attempts SET status=?,response=?,elapsed_ms=?,units=1
                                  WHERE request=? AND status='pending'""",
                (status, encode(response), elapsed_ms, request),
            )
            if updated.rowcount != 1:
                raise Conflict("请求已结算")

    def fail(self, rid, message=None):
        with self.db(True) as db:
            run = self._run(db, rid)
            db.execute("DELETE FROM attempts WHERE run=? AND status='reserved'", (rid,))
            missing = db.execute(
                "SELECT 1 FROM attempts WHERE run=? AND status='pending'", (rid,)
            ).fetchone()
            if run["config"].get("live") and billing.report(db, rid)["unknown"]:
                missing = True
            # 余额或次数不足未派发时，单独标记为预检中止，避免统计为世界提交失败。
            code = "unknown_request" if missing else ("preflight" if message else "commit_failure")
            db.execute("INSERT INTO faults SELECT id,turn+1,? FROM runs WHERE id=?", (code, rid))
            phase = "review" if missing else ("done" if run["phase"] == "stopping" else "paused")
            error = "存在未结算请求，请核对模拟额度" if missing else "提交中断，重试将复用已保存响应"
            if run["config"].get("live"):
                error = (
                    "有未确认费用，请逐笔核对" if missing else (message or "提交中断，请检查账本后继续")
                )
            if missing and run["phase"] == "stopping" and run["config"].get("live"):
                error = billing.FINAL_REVIEW
            db.execute(
                "UPDATE runs SET phase=?,fault=?,version=version+1 WHERE id=?", (phase, error, rid)
            )

    def commit(self, rid, events, state):
        turn = state["turn"]
        with self.db(True) as db:
            run = self._run(db, rid)
            if run["turn"] != turn - 1 or run["phase"] not in (
                "running",
                "stepping",
                "pausing",
                "stopping",
            ):
                raise Conflict("不能重复提交或跳过轮次")
            now = office.stamp()
            for e in events:
                # 输入与原始响应以请求号关联，历史查询只读，避免复制一份不一致的输入。
                db.execute(
                    "INSERT INTO events VALUES(?,?,?,?,?,?,?)",
                    (
                        rid,
                        turn,
                        e["actor"],
                        e["status"],
                        e.get("action", {}).get("kind"),
                        e["request"],
                        encode(
                            {
                                "core": __version__,
                                "time": now,
                                "commit": run["version"] + 1,
                                **{k: v for k, v in e.items() if k != "raw"},
                            }
                        ),
                    ),
                )
            db.execute("INSERT INTO frames VALUES(?,?,?)", (rid, turn, encode(state)))
            if run["phase"] == "stopping" or turn >= run["config"]["limit"]:
                phase = "done"
            elif run["phase"] == "running":
                phase = "running"
            else:
                phase = "paused"
            fault = None
            if run["config"].get("live"):
                if billing.report(db, rid)["unknown"]:
                    fault = billing.FINAL_REVIEW if phase == "done" else "有未确认费用，请逐笔核对"
                    phase = "review"
                elif phase != "done" and any(e.get("cost_overrun") for e in events):
                    phase, fault = "paused", "实际用量估算超过预留，请复核费率与账单。"
                elif phase != "done" and any(
                    e["status"] in ("invalid", "late", "remote_error", "timeout", "unsent", "lost")
                    for e in events
                ):
                    phase = "paused"
                    fault = "存在未执行或无效的请求，请在模型与用量中复核。"
            db.execute(
                "UPDATE runs SET turn=?,phase=?,fault=?,version=version+1 WHERE id=?",
                (turn, phase, fault, rid),
            )

    @staticmethod
    def records(db, rid, turn=None, *, after=0, actor=None, limit=None):
        sql = """SELECT e.turn,e.body,a.view,a.elapsed_ms,a.units,a.response FROM events e
               LEFT JOIN attempts a ON a.request=e.request WHERE e.run=?"""
        args = [rid]
        if turn is not None:
            sql += " AND e.turn=?"
            args.append(turn)
        # 事件序号由已提交轮次和固定成员顺序生成，刷新后可从最后一条继续读。
        members = Store._run(db, rid)["config"]["members"]
        sql += " AND ((e.turn-1)*?+CAST(substr(e.actor,2) AS INTEGER))>?"
        args.extend([members, after])
        if actor:
            sql += " AND e.actor=?"
            args.append(actor)
        sql += " ORDER BY e.turn,e.actor"
        if limit is not None:
            sql += " LIMIT ?"
            args.append(limit)
        for r in db.execute(sql, args):
            event = json.loads(r["body"])
            # 0.1.0 尚无版本字段。读取旧记录时补充显示，不改变原数据。
            event.setdefault("core", "0.1.0")
            seq = (r["turn"] - 1) * members + int(event["actor"][1:])
            yield dict(
                **event,
                seq=seq,
                run=rid,
                round=r["turn"],
                revision=r["turn"],
                view=json.loads(r["view"]) if r["view"] else None,
                elapsed_ms=r["elapsed_ms"],
                raw=json.loads(r["response"]) if r["response"] else None,
                units=r["units"],
            )

    def read(self, rid, turn=None):
        """一次读事务内固定同一版指针，避免时间轴和明细来自不同提交。"""
        with self.db() as db:
            run = self._run(db, rid)
            cursor = run["turn"] if turn is None else turn
            state = self.frame(db, rid, cursor)
            task = state["task"]
            timeline = [
                dict(r)
                for r in db.execute(
                    "SELECT turn,actor,status,kind,request IS NOT NULL AS requested FROM events WHERE run=? ORDER BY turn,actor",
                    (rid,),
                )
            ]
            ledger = dict(
                db.execute(
                    """SELECT count(*) requests,coalesce(sum(units),0) spent,
                count(*)-count(units) pending FROM attempts WHERE run=?""",
                    (rid,),
                ).fetchone()
            )
            s = office.project(db, run, cursor)
            by_actor = [
                dict(row)
                for row in db.execute(
                    """SELECT actor, count(*) requests, sum(units) spent,
                   sum(length(view)+coalesce(length(response),0)) chars FROM attempts
                   WHERE run=? AND turn<=? GROUP BY actor ORDER BY actor""",
                    (rid, cursor),
                )
            ]
            s["usage"] = by_actor
            return dict(
                **run,
                office=s,
                billing=billing.report(db, rid) if run["config"].get("live") else None,
                round=cursor,
                task=task,
                initial=state["initial"],
                timeline=timeline,
                collaboration=office.prepare(collaboration.project(db, run, cursor), s, run),
                steps=state["steps"],
                graph_steps=0,
                best=state["best"],
                ledger=ledger,
                events=list(self.records(db, rid, cursor)),
            )
