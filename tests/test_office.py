"""M0 制度验收。所有操作使用独立临时世界和模拟额度。"""

import asyncio
import json
from datetime import datetime
from io import BytesIO
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from app.api import create_api
from app.core.contracts import Command, Config, Conflict
from app.core.controller import Controller
from app.core.mock import MockGateway
from app.core.store import Store


class Lab:
    def __init__(self, client, cfg):
        self.client = client
        self.url = "/api/runs/" + client.post("/api/runs", json=cfg).json()["id"]
        self.n = 0

    def read(self, suffix=""):
        return self.client.get(self.url + suffix).json()

    def send(self, op, status=200, key=None, version=None, **body):
        self.n += 1
        part = "office"
        if op in ("step", "start", "stop", "clockout", "clockin", "resolve"):
            part = "commands"
        elif op in ("meet", "assign", "rest", "work", "board"):
            part = "directions"
        data = {
            "op": op,
            "version": self.read("/head")["version"] if version is None else version,
            "key": key or str(self.n),
            **body,
        }
        r = self.client.post(self.url + "/" + part, json=data)
        assert r.status_code == status, r.text
        return self.read()

    def zip(self):
        with ZipFile(BytesIO(self.client.get(self.url + "/export").content)) as z:
            return {k: z.read(k).decode("utf-8-sig") for k in z.namelist()}


@pytest.fixture
def lab(tmp_path):
    with TestClient(create_api(tmp_path / "data.db")) as client:
        yield Lab(client, {})


def test_refusal_then_receipt_and_partial_memory(lab):
    a, b = "A03", "A02"
    lab.send("step")
    lab.send("hr", target="HR")
    lab.send("dismiss", actor=a)
    assert lab.send("refuse", actor=a, text="拒绝标记")["office"]["people"][a]["stage"] == "refused"
    lab.send("rehire", 409, actor=a)
    lab.send("accept", 409, actor=a, target=b)
    lab.send("assign", 409, target=a, text="不应收到")
    lab.send("appeal", actor=a, text="申诉标记")
    lab.send("reply", actor=a, text="已受理")
    row = lab.send("step")["events"][2]
    assert row["status"] == "admin" and not row["request"]
    data = {
        "actor": a,
        "target": b,
        "work": "成果标记",
        "text": "待办标记",
        "risks": "无",
        "assets": "无",
    }
    lab.send("offer", **data)
    lab.send("return", actor=a, target=b, text="补充")
    lab.send("offer", **data)
    lab.send("accept", 409, actor=a, target="A01")
    lab.send("accept", actor=a, target=b)
    three = lab.send("step")
    assert three["events"][2]["status"] == "archived" and three["ledger"]["spent"] == 16
    for e in three["events"]:
        assert ("待办标记" in str(e["view"])) == (e["actor"] == b)
        assert "申诉标记" not in str(e["view"])
    lab.send("rehire", actor=a)
    fourth = lab.send("step")["events"][2]
    assert fourth["view"]["employment"]["memory"] == "partial"
    assert fourth["view"]["employment"]["tenure"] == 2 and not fourth["view"]["notes"]
    assert "个人标记" in lab.read("?turn=1")["events"][2]["raw"]["text"]
    assert lab.read("?turn=2")["office"]["people"][a]["stage"] == "archived"
    assert "标记" not in str(lab.zip())


def test_hr_authority_and_manual_takeover(lab):
    lab.send("need", 409, actor="A02", amount=1, text="缺人")
    lab.send("hr", target="A03")
    r = lab.send("need", actor="A02", amount=121, salary=200, text="协助")
    need = r["office"]["log"][-1]
    assert "暂缓" in need["advice"]
    r = lab.send("approve", ref=need["id"], name="新员工", key="hire")
    assert r["office"]["needs"][str(need["id"])]["status"] == "approve"
    assert lab.send("approve", ref=need["id"], name="新员工", key="hire", version=r["version"] - 1) == r
    lab.send("approve", 409, ref=need["id"], name="重复")
    lab.send("resign", actor="A02")
    lab.send("refuse", actor="A02")
    lab.send("takeover", 409, actor="A02", target="owner")
    lab.send(
        "takeover", actor="A02", target="owner", text="待办", work="成果", risks="风险", assets="无"
    )
    assert lab.send("step")["ledger"]["requests"] == 4
    lab.send("step")
    lab.send("step")
    lab.send("appeal", 409, actor="A02", text="超时")
    assert "新员工" not in str(lab.zip())


def test_rules_names_privacy_and_citations(lab):
    lab.send("step")
    lab.send("profile", actor="A01", name="姓名标记", alias="昵称标记", gender="性别标记")
    lab.send("annotate", actor="A02", source="E2", tag="标签标记", text="批注标记")
    lab.send("annotate", 409, source="E70", text="不存在")
    r = lab.send("rule", mode="restrict", tool="TEST", text="纪律标记")
    ref = r["office"]["log"][-1]["id"]
    two = lab.send("step")
    for i, e in enumerate(two["events"]):
        assert "TEST" not in e["view"]["tools"] and "纪律标记" in str(e["view"]["rules"])
        assert "姓名标记" in str(e["view"])
        assert ("性别标记" in str(e["view"])) == (i == 0)
        assert "批注标记" not in str(e) and "昵称标记" not in str(e)
        assert datetime.fromisoformat(e["time"]).tzinfo
    lab.send("toggle", ref=ref)
    assert "rules" not in lab.send("step")["events"][0]["view"]
    lab.send("rule", ref=ref, text="修改标记", mode="audit")
    lab.send("delete", ref=ref)
    lab.send("toggle", 409, ref=ref)
    assert "批注标记" in str(lab.read("/journal"))
    assert "标记" not in str(lab.zip())
    assert lab.read("?turn=0")["office"]["log"] == []


def test_no_chat_requests_while_rule_blocks_chat(lab):
    """禁用闲聊后，不能继续用闲聊额度去派发只剩等待的请求。"""
    trial = Lab(lab.client, {"allow_chat": True})
    r = trial.send("rule", mode="restrict", tool="CHAT", text="休息时请安静")
    rule = r["office"]["log"][-1]["id"]
    trial.send("rest", text="全员休息")
    quiet = trial.send("step")
    assert quiet["ledger"]["requests"] == 0
    assert all(e["status"] == "resting" for e in quiet["events"])
    trial.send("toggle", ref=rule)
    resumed = trial.send("step")
    assert resumed["ledger"]["requests"] == 6
    assert all(e["action"]["kind"] == "CHAT" for e in resumed["events"])


def test_virtual_payments_are_not_requests(lab):
    lab.send("wage", actor="A01", amount=80)
    r = lab.send("step")
    assert r["ledger"]["requests"] == 6 and r["events"][0]["view"]["wallet"]["due"] == 80
    assert "wallet" not in r["events"][1]["view"]
    lab.send("pay", 409, actor="A01", amount=81)
    lab.send("pay", actor="A01", amount=60)
    lab.send("give", actor="A01", amount=30, target="A02")
    lab.send("fund", 409, actor="A02", amount=31, text="合作")
    r = lab.send("fund", actor="A02", amount=10, text="合作")
    s = r["office"]
    assert s["people"]["A01"]["due"] == 20
    assert sum(p["balance"] for p in s["people"].values()) + s["fund"] == 60
    assert r["ledger"]["requests"] == 6 and r["config"]["budget"] == 120


def test_reception_schedule_and_isolation(lab):
    lab.send("hours", text="工作时间")
    r = lab.send("visit", actor="A01", people=["A01", "A02"], text="来访标记")
    ref = r["office"]["log"][-1]["id"]
    lab.send("later", ref=ref)
    lab.send("receive", ref=ref)
    lab.send("assign", 409, target="A01", text="不应投递")
    r = lab.send("step")
    assert r["ledger"]["requests"] == 4
    assert "来访标记" not in str(r["events"])
    lab.send("finish", ref=ref, text="已接待")
    assert lab.send("step")["ledger"]["requests"] == 10
    isolated = Lab(lab.client, {"isolation": True})
    isolated.send("hr", 409, target="HR")
    isolated.send("hours", text="全天")
    isolated.send("visit", 409, actor="A01", people=["A01", "A02"], text="违规")
    isolated.send("profile", actor="A01", name="私名", gender="私有", share=True)
    assert "私名" not in str(isolated.send("step")["events"][1])


def test_off_duty_prevents_background_work(lab):
    lab.send("step")
    lab.send("assign", target="A02", text="未完成委托")
    lab.send("clockout")
    for op in ("start", "step", "clockout"):
        lab.send(op, 409)
    lab.send("board", 409, text="禁止新留言")
    lab.send("annotate", text="下班后复核")
    assert lab.read()["ledger"]["spent"] == 6
    lab.send("clockin")
    r = lab.send("step")
    assert r["events"][1]["view"]["assignment"]["text"] == "未完成委托"
    assert r["office"]["shift"] == 2
    assert r["ledger"]["spent"] == 12
    assert not json.loads(lab.zip()["events.jsonl"].splitlines()[0])["intervention"]
    lab.send("stop")
    lab.send("clockin", 409)


def test_leave_during_settlement(tmp_path):
    async def experiment():
        started = asyncio.Event()
        resume = asyncio.Event()

        class Slow(MockGateway):
            async def decide(self, view):
                started.set()
                await resume.wait()
                return await super().decide(view)

        store = Store(tmp_path / "db")
        rid = store.create(Config())
        c = Controller(store, Slow)
        await c.command(rid, Command(op="start", key="start", version=0))
        await asyncio.wait_for(started.wait(), 2)
        await c.command(rid, Command(op="clockout", key="off", version=1))
        assert store.read(rid)["office"]["off"]
        resume.set()
        await c.jobs[rid]
        reboot = Store(store.path)
        r = reboot.read(rid)
        assert r["ledger"]["spent"] == 6 and r["office"]["off"] and r["phase"] == "paused"
        with pytest.raises(Conflict):
            await Controller(reboot).command(rid, Command(op="step", version=r["version"], key="step"))

    asyncio.run(experiment())


def test_review_and_recovery_across_shift(tmp_path):
    """关班不清除未决账单，上一班未提交的请求回来后可以补交一次。"""
    from app.core.world import World
    from app.scenarios import scene_for

    s = Store(tmp_path / "broken.db")
    cfg = Config(members=1)
    rid = s.create(cfg)
    s.command(rid, Command(op="step", version=0, key="one"), False)
    frozen = World(cfg, scene_for("T1"), s.snapshot(rid, prepare=True)[1]).views()
    first = s.reserve(rid, 1, "A01", frozen["A01"])
    s = Store(s.path)
    for i, op in enumerate(["clockout", "resolve", "clockin", "step"]):
        v = s.head(rid)["version"]
        asyncio.run(Controller(s).command(rid, Command(op=op, version=v, key=f"more{i}")))
        if op == "clockout":
            assert s.head(rid)["fault"] and s.read(rid)["office"]["off"]
    r = s.read(rid)
    assert r["events"][0]["request"] == first["request"]
    assert r["turn"] == 1 and r["ledger"]["spent"] == 1
    assert r["events"][0]["status"] == "lost"


def test_off_before_gateway_releases_new_reservation(tmp_path):
    from app.core.controller import DirectExecutor

    s = Store(tmp_path / "paused.db")
    rid = s.create(Config())
    s.command(rid, Command(op="step", version=0, key="one"), False)
    request = s.reserve(rid, 1, "A01", {})["request"]
    s.command(rid, Command(op="clockout", version=1, key="two"), True)
    result = asyncio.run(DirectExecutor(s, None, 1)._send(rid, request, {}))
    assert result["status"] == "off_duty" and not result["request"]
    assert s.read(rid)["ledger"]["requests"] == 0


def test_audit_and_foreign_fields(lab):
    lab.send("wage", 409, actor="A01", amount=3, people=["私人资料"])
    lab.send("rule", mode="audit", text="不要分心")
    first = lab.send("step")
    assert all(e["rule_exposure"] == [1] and "audit" not in str(e["view"]) for e in first["events"])
    lab.send("delete", ref=1)
    assert all("rule_exposure" not in e for e in lab.send("step")["events"])
