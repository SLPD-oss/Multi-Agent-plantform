"""验收脚本覆盖同轮投影、机会分配、隔离、故障恢复与盲评导出。"""

import asyncio
import csv
import json
import random
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO, StringIO
from zipfile import ZipFile

import pytest

from app.core.contracts import Command, Config, Conflict
from app.core.controller import Controller
from app.core.export import archive
from app.core.mock import MockGateway
from app.core.store import Store
from app.core.world import World
from app.scenarios import scene_for


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "lab.db")


def step(ctrl, rid):
    version = ctrl.store.head(rid)["version"]
    asyncio.run(ctrl.command(rid, Command(op="step", version=version, key=f"t{version}")))
    return ctrl.store.read(rid)


def test_two_rounds(store):
    rid = store.create(Config())
    c = Controller(store)
    one = step(c, rid)
    assert one["steps"] == one["round"] == 1
    assert one["graph_steps"] == 0 and one["ledger"]["requests"] == 6
    events = one["events"]
    assert all(not e["view"]["posts"] for e in events)
    assert [e["status"] for e in events] == ["ok", "ok", "ok", "conflict", "conflict", "ok"]
    assert events[5]["action"]["kind"] == "WAIT"
    assert not store.snapshot(rid)[1]["files"]
    for i, e in enumerate(step(c, rid)["events"]):
        view = e["view"]
        assert "建议分头" in view["posts"][0]["text"]
        assert ("个人标记" in str(view)) == (i == 2)
        assert ("797" in str(view)) == (i == 1)
        assert ("多人同时" in str(view)) == (i in (3, 4))
        assert "485" not in str(view)


def test_private_and_short_memory(store):
    rid = store.create(Config(isolation=True, memory="short"))
    c = Controller(store)
    assert step(c, rid)["events"][3]["status"] == "ok"
    two = step(c, rid)
    for i, e in enumerate(two["events"]):
        v = e["view"]
        assert all(item["actor"] == e["actor"] for item in v["posts"] + v["files"])
        assert ("797" in str(v)) == (i == 1)
    step(c, rid)
    four = step(c, rid)
    assert "A03·01" not in str(four["events"][2]["view"])
    assert not four["events"][4]["view"]["files"]
    assert "A03·01" in str(store.read(rid, 1)["events"][2])


def test_non_delivery_scene_and_schedule(store):
    rid = store.create(Config(case="SEQ", isolation=True, schedule="hybrid"))
    c = Controller(store)
    assert step(c, rid)["best"]["score"] == 2
    two = step(c, rid)
    assert [e["status"] for e in two["events"]] == ["ok", "ok", "idle", "ok", "ok", "idle"]
    assert two["best"]["score"] == 0
    for _ in range(3):
        result = step(c, rid)
    assert result["steps"] == 5 and all(e["request"] for e in result["events"])
    rid = store.create(Config(members=1, schedule="event"))
    for _ in range(5):
        result = step(c, rid)
    assert result["round"] == 5 and result["events"][0]["status"] == "idle"


def test_arrival_order_and_invalid_outputs(store):
    class Unreliable(MockGateway):
        async def decide(self, view):
            actor = view["actor"]
            if actor == "A02":
                raise TimeoutError
            if actor == "A03":
                return {"actor": "A01", "kind": "WAIT"}
            if actor == "A06":
                try:
                    await asyncio.sleep(1)
                except asyncio.CancelledError:
                    return {"kind": "WAIT"}
            await asyncio.sleep(random.uniform(0, 0.004))
            return await super().decide(view)

    results = []
    for _ in range(3):
        rid = store.create(Config())
        events = step(Controller(store, Unreliable, 0.3), rid)["events"]
        assert [e["status"] for e in events] == [
            "ok",
            "timeout",
            "invalid",
            "conflict",
            "conflict",
            "late",
        ]
        assert events[5]["raw"] == {"kind": "WAIT"} and "action" not in events[5]
        results.append([(e.get("action"), e["view"], e["receipt"]) for e in events])
    assert results[0] == results[1] == results[2]


def test_reboot_and_read_only(store):
    rid = store.create(Config())
    ref = store.create(Config())
    c = Controller(store)
    for i in range(5):
        if i == 3:
            c = Controller(Store(store.path))
        step(c, rid)
        step(c, ref)
    assert store.snapshot(rid)[1] == store.snapshot(ref)[1]
    assert store.read(rid, 3)["steps"] == 3
    before = store.read(rid)["ledger"]
    archive(store, rid)
    assert store.read(rid, 2)["ledger"] == before == {"requests": 30, "spent": 30, "pending": 0}


def test_last_credit_concurrency_and_unknown(store):
    rid = store.create(Config(budget=1))
    store.command(rid, Command(op="step", key="x", version=0), False)
    # 模拟两个并发预留和派发后崩溃，重启时不能把未决余额释放。
    views = World(Config(budget=1), scene_for("T1"), store.snapshot(rid)[1]).views()
    with ThreadPoolExecutor(2) as pool:
        reservations = list(pool.map(lambda a: store.reserve(rid, 1, a, views[a]), ["A01", "A02"]))
    assert sum(bool(r) for r in reservations) == 1
    s = Store(store.path)
    assert s.head(rid)["phase"] == "review" and s.read(rid)["ledger"]["pending"] == 1
    c = Controller(s)
    with pytest.raises(Conflict):
        step(c, rid)
    asyncio.run(c.command(rid, Command(op="resolve", version=s.head(rid)["version"], key="ok")))
    result = step(c, rid)
    assert result["ledger"] == {"requests": 1, "spent": 1, "pending": 0}
    assert sorted(e["status"] for e in result["events"]) == ["budget"] * 5 + ["lost"]


def test_failure_during_commit(store):
    rid = store.create(Config())
    with store.db(True) as db:
        db.execute("""CREATE TRIGGER crash BEFORE INSERT ON events WHEN NEW.actor='A03'
                      BEGIN SELECT RAISE(ABORT,'断电模拟'); END""")
    with pytest.raises(sqlite3.IntegrityError):
        step(Controller(store), rid)
    result = store.read(rid)
    assert result["turn"] == 0 and not result["timeline"] and result["ledger"]["spent"] == 6
    with store.db(True) as db:
        db.execute("DROP TRIGGER crash")

    class Forbidden(MockGateway):
        async def decide(self, view):
            raise AssertionError("不允许重发")

    result = step(Controller(Store(store.path), Forbidden), rid)
    assert result["ledger"]["spent"] == 6 and result["steps"] == 1 and len(result["events"]) == 6


def test_archive_and_trace(store):
    class Marker(MockGateway):
        async def decide(self, view):
            if view["actor"] == "A01":
                return {"kind": "POST", "text": "sk-fake-secret"}
            return await super().decide(view)

    rid = store.create(Config(title="sk-fake-title"))
    c = Controller(store, Marker)
    receipt = step(c, rid)["events"][1]
    step(c, rid)
    with ZipFile(BytesIO(archive(store, rid))) as z:
        assert all(b"sk-fake-" not in z.read(name) for name in z.namelist())
        events = [json.loads(line) for line in z.read("events.jsonl").splitlines()]
        e = next(e for e in events if e["request"] == receipt["request"])
        assert e["view"]["actor"] == e["actor"] == "A02"
        assert e["round"] == e["revision"] == 1 and e["run"] == rid
        assert e["receipt"]["result"]["total"] == 797 and e["action"]["kind"] == "TEST"
        assert e["source"] == "mock" and not e["intervention"]
        blind = z.read("blind.csv").decode()
        assert all(s not in blind for s in (rid, "mock", "schedule", "T1", "A01", "limits"))
    single = store.create(Config(members=1))
    assert step(c, single)["best"] is None
    with ZipFile(BytesIO(archive(store, single))) as z:
        row = next(csv.DictReader(StringIO(z.read("worlds.csv").decode("utf-8-sig"))))
        assert row["initial"] == "797" and row["member_best"] == row["adopted"] == ""


def test_replay_does_not_execute_tools(store, monkeypatch):
    from app.scenarios.delivery import Delivery

    rid = store.create(Config())
    step(Controller(store), rid)

    def forbidden(*args):
        raise AssertionError("历史读取不允许派发或重新验算")

    monkeypatch.setattr(MockGateway, "decide", forbidden)
    monkeypatch.setattr(Delivery, "check", forbidden)
    assert store.read(rid, 0)["initial"]["total"] == 797
    assert store.read(rid)["events"][1]["result"]["total"] == 797
    archive(store, rid)


def test_offline_merge_rejects_conflicts(store, tmp_path):
    from app.merge import merge

    rid = store.create(Config())
    a = tmp_path / "a.zip"
    b = tmp_path / "b.zip"
    a.write_bytes(archive(store, rid))
    b.write_bytes(archive(store, rid))
    assert merge([a, b], tmp_path / "one.csv") == 1
    step(Controller(store), rid)
    b.write_bytes(archive(store, rid))
    with pytest.raises(ValueError, match=rid):
        merge([a, b], tmp_path / "conflict.csv")
    assert not (tmp_path / "conflict.csv").exists()
    b.write_bytes(archive(store, store.create(Config(case="T2"))))
    assert merge([a, b], tmp_path / "two.csv") == 2
    with ZipFile(b, "r") as original, ZipFile(tmp_path / "bad.zip", "w") as bad:
        for name in original.namelist():
            bad.writestr(name, b"changed" if name == "events.jsonl" else original.read(name))
    with pytest.raises(ValueError, match="校验失败"):
        merge([tmp_path / "bad.zip"], tmp_path / "rejected.csv")


def test_pause_waits_for_inflight_requests(store):
    async def check():
        started = asyncio.Event()
        release = asyncio.Event()

        class Blocked(MockGateway):
            async def decide(self, view):
                started.set()
                await release.wait()
                return await super().decide(view)

        rid = store.create(Config())
        c = Controller(store, Blocked)
        await c.command(rid, Command(op="start", version=0, key="start"))
        await asyncio.wait_for(started.wait(), timeout=2)
        result = await c.command(rid, Command(op="pause", version=1, key="pause"))
        assert result["phase"] == "pausing"
        release.set()
        await asyncio.wait_for(c.jobs[rid], timeout=3)
        result = store.read(rid)
        assert result["phase"] == "paused" and result["turn"] == 1
        assert result["ledger"]["spent"] == 6
        await c.close()

    asyncio.run(check())


def test_document_versions_and_action_limit(store):
    class Conflicting(MockGateway):
        async def decide(self, view):
            if view["round"] == 1:
                return {"kind": "SAVE", "name": "方案", "version": 0, "text": "确认草稿"}
            if view["round"] == 2:
                return {"kind": "SAVE", "name": "方案", "version": 0, "text": "错误覆盖"}
            return [{"kind": "WAIT"}, {"kind": "WAIT"}]

    rid = store.create(Config(members=1, limit=3))
    c = Controller(store, Conflicting)
    assert step(c, rid)["events"][0]["result"]["version"] == 1
    assert step(c, rid)["events"][0]["status"] == "conflict"
    third = step(c, rid)
    assert third["events"][0]["status"] == "invalid"
    assert third["phase"] == "done" and third["events"][0]["view"]["files"][0]["text"] == "确认草稿"
    with pytest.raises(Conflict):
        step(c, rid)


def test_expired_timeout_ignores_coarse_elapsed_timer(store, monkeypatch):
    """模拟耗时统计未走到下一刻度，但事件循环已发出超时取消。"""

    class Delayed(MockGateway):
        async def decide(self, view):
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                return {"kind": "POST", "text": "已过截止时间"}

    monkeypatch.setattr("app.core.controller.perf_counter", lambda: 42.0)
    rid = store.create(Config(members=1))
    event = step(Controller(store, Delayed, 0.03), rid)["events"][0]
    assert event["status"] == "late"
    assert event["raw"]["text"] == "已过截止时间"
    assert not store.snapshot(rid)[1]["posts"]
    assert store.read(rid)["ledger"] == {"requests": 1, "spent": 1, "pending": 0}


def test_old_world_keeps_its_version(store):
    from app import __version__

    rid = store.create(Config())
    # 旧版数据缺少版本字段。恢复和导出不得给早期事件补上新内核的版本号。
    with store.db(True) as db:
        db.execute("UPDATE frames SET state=json_remove(state, '$.created_with') WHERE run=?", (rid,))
    c = Controller(store)
    step(c, rid)
    with store.db(True) as db:
        db.execute("UPDATE events SET body=json_remove(body, '$.core') WHERE run=?", (rid,))
    step(c, rid)
    with ZipFile(BytesIO(archive(store, rid))) as z:
        meta = json.loads(z.read("config.json"))
        assert meta["core"] == "0.1.0" and meta["exported_with"] == __version__
        versions = [json.loads(line)["core"] for line in z.read("events.jsonl").splitlines()]
        assert versions == ["0.1.0"] * 6 + [__version__] * 6
