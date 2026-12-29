"""通过本机接口核验留言、单独投递、讨论、确认与历史边界。"""

import csv
import json
from io import BytesIO, StringIO
from uuid import uuid4
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from app.api import create_api


@pytest.fixture
def client(tmp_path):
    with TestClient(create_api(tmp_path / "lab.db")) as api:
        yield api


class Run:
    def __init__(self, client, **cfg):
        self.api = client
        self.url = "/api/runs/" + client.post("/api/runs", json=cfg).json()["id"]

    def read(self, turn=None):
        return self.api.get(self.url, params={} if turn is None else {"turn": turn}).json()

    def send(self, op, text="示例", expected=200, **extra):
        data = {"op": op, "key": uuid4().hex, "version": self.read()["version"], **extra}
        if op in ("step", "stop"):
            answer = self.api.post(self.url + "/commands", json=data)
        else:
            answer = self.api.post(self.url + "/directions", json={**data, "text": text})
        assert answer.status_code == expected, answer.text
        return self.read()


def test_board_is_a_projection_with_a_two_round_window(client):
    run = Run(client)
    run.send("step")
    old = run.read()["version"]
    state = run.send("board", "复核配送条件", key="once")
    assert state == run.send("board", "复核配送条件", key="once", version=old)
    run.send("board", "另一内容", key="once", expected=409)
    run.send("board", "过期请求", version=old, expected=409)
    assert state["ledger"]["spent"] == 6
    assert run.read(0)["collaboration"]["board"] == []
    second = run.send("step")
    assert all(any(p["text"] == "复核配送条件" for p in e["view"]["posts"]) for e in second["events"])
    replies = [p for p in second["collaboration"]["board"] if p.get("reply")]
    assert {p["reply"] for p in replies} == {"A01", "研究者"}
    run.send("step")
    fourth = run.send("step")
    assert all("复核配送条件" not in str(e["view"]["posts"]) for e in fourth["events"])
    assert "复核配送条件" in str(fourth["collaboration"]["board"])


def test_personal_assignment_and_export(client):
    run = Run(client, schedule="event")
    run.send("step")
    run.send("assign", "个人安排", target="A02")
    run.send("assign", "重复", target="A02", expected=409)
    run.send("assign", "不存在", target="A07", expected=409)
    run.send("assign", "请验算", target="A03")
    run.send("meet", expected=409)
    state = run.send("step")
    assert state["events"][1]["action"]["kind"] == "NOTE"
    assert state["events"][2]["action"]["kind"] == "TEST"
    assert all("个人安排" not in str(e) for e in state["events"] if e["actor"] != "A02")
    assert "个人安排" not in str(state["collaboration"]["board"])
    assert all("assignment" not in e["view"] for e in run.send("step")["events"] if e["view"])
    with ZipFile(BytesIO(client.get(run.url + "/export").content)) as z:
        assert all("个人安排".encode() not in z.read(name) for name in z.namelist())
        logs = [json.loads(line) for line in z.read("events.jsonl").splitlines()]
        assert all(e["intervention"] == (e["round"] > 1) for e in logs)


@pytest.mark.parametrize("cfg", [{"members": 1}, {"isolation": True}])
def test_no_leak_between_isolated_members(client, cfg):
    run = Run(client, **cfg)
    run.send("meet", expected=409)
    run.send("board", expected=409)
    run.send("step")
    run.send("assign", "仅本人", target="A01")
    state = run.send("step")
    assert not state["collaboration"]["shared"] and not state["collaboration"]["board"]
    assert state["events"][0]["view"]["assignment"]["text"] == "仅本人"
    assert all("仅本人" not in str(e) for e in state["events"][1:])


@pytest.mark.parametrize("case", ["T1", "T2", "T3", "SEQ"])
def test_meeting_proposals_decision_and_history(client, case):
    run = Run(client, case=case, members=3, schedule="event")
    opened = run.send("meet", "集体讨论运费与线路")
    assert opened["turn"] == 0 and opened["ledger"]["requests"] == 0
    run.send("meet", expected=409)
    run.send("assign", target="A01", expected=409)
    run.send("decide", proposal=1, expected=409)
    first = run.send("step")
    assert not first["collaboration"]["board"] and first["best"] is None
    assert all(
        e["action"]["kind"] == "SPEAK" and not e["view"]["meeting"]["speeches"] for e in first["events"]
    )
    second = run.send("step")
    assert all("补充对比" in e["action"]["text"] for e in second["events"])
    meeting = second["collaboration"]["meetings"][0]
    assert len(meeting["speeches"]) == 6
    s = meeting["speeches"][1]
    run.send("decide", proposal=99, expected=409)
    confirmed = run.send("decide", "采用备选", proposal=s["seq"])
    outcome = confirmed["collaboration"]["meetings"][0]["outcome"]
    assert outcome["choice"]["plan"] == s["plan"]
    assert run.read(1)["collaboration"]["meetings"][0]["outcome"] is None
    assert len(run.read(1)["collaboration"]["meetings"][0]["speeches"]) == 3
    with ZipFile(BytesIO(client.get(run.url + "/export").content)) as z:
        assert all("采用备选".encode() not in z.read(name) for name in z.namelist())
        row = next(csv.DictReader(StringIO(z.read("worlds.csv").decode("utf-8-sig"))))
        assert row["adopted"] == str(s["score"]) and row["member_best"] == ""
    run.send("decide", proposal=s["seq"], expected=409)
    run.send("meet", "新议题")
    third = run.send("step")
    assert all(
        e["view"]["decision"] == outcome and not e["view"]["meeting"]["speeches"]
        for e in third["events"]
    )
    run.send("decide", proposal=s["seq"], expected=409)
    run.send("close")
    assert all("meeting" not in e["view"] for e in run.send("step")["events"] if e["view"])


def test_budget_and_last_round(client):
    limited = Run(client, budget=2)
    limited.send("assign", target="A03", expected=409)
    limited.send("meet", expected=409)
    run = Run(client, limit=1)
    run.send("meet")
    assert run.send("step")["phase"] == "done"
    run.send("board", expected=409)
    run.send("decide", proposal=1)
    assert run.read()["ledger"]["spent"] == 6


def test_unverified_speech_and_reply_are_not_published(client):
    """模拟越权或损坏的响应，白板和决议只能来自成功提交的动作。"""

    class InvalidGateway:
        def __init__(self, scene):
            self.scene = scene

        async def decide(self, view):
            if "meeting" in view:
                return {"kind": "SPEAK", "text": "无效提案", "plan": None}
            if view["actor"] == "A01":
                return {"kind": "POST", "reply": "A02", "text": "不可见的留言"}
            return {"kind": "SPEAK", "text": "越过会议", "plan": self.scene.sample(1)}

    client.app.state.controller.gateway = InvalidGateway
    run = Run(client, members=2)
    state = run.send("step")
    assert all(e["status"] == "invalid" for e in state["events"])
    assert not state["collaboration"]["board"]
    run.send("meet")
    state = run.send("step")
    assert all(e["status"] == "invalid" for e in state["events"])
    assert not state["collaboration"]["meetings"][0]["speeches"]
    run.send("decide", proposal=3, expected=409)


def test_profile_scope_and_redaction(client):
    profile = {
        "job": "配运顾问",
        "trait": "偏好核验",
        "memo": "私人约定",
        "share": True,
        "blocked": ["POST"],
    }
    run = Run(client, profiles={"A01": profile})
    state = run.send("step")
    first, peer, *_ = state["events"]
    assert first["view"]["profile"]["memo"] == "私人约定"
    assert first["action"]["kind"] == "WAIT"
    assert "POST" not in first["view"]["tools"]
    assert peer["view"]["public_jobs"] == {"A01": "配运顾问"}
    assert "profile" not in peer["view"]
    assert "私人约定" not in str(peer)
    with ZipFile(BytesIO(client.get(run.url + "/export").content)) as z:
        for name in z.namelist():
            for value in ("私人约定", "偏好核验", "配运顾问"):
                assert value.encode() not in z.read(name)
        assert all(json.loads(line)["intervention"] for line in z.read("events.jsonl").splitlines())
    isolated = Run(client, profiles={"A01": profile}, isolation=True)
    assert "public_jobs" not in isolated.send("step")["events"][1]["view"]
    for bad in (
        {"members": 1, "allow_chat": True},
        {"isolation": True, "allow_chat": True},
        {"members": 1, "profiles": {"A02": profile}},
        {"profiles": {"A02": {"blocked": ["ADMIN"]}}},
    ):
        assert client.post("/api/runs", json=bad).status_code == 422


def test_rest_scope_window_and_recall(client):
    run = Run(client, allow_chat=True, chat_rounds=1)
    run.send("step")
    assert run.send("break")["collaboration"]["resting"] == {"A02": 1, "A05": 1}
    assert run.read(0)["collaboration"]["resting"] == {}
    second = run.send("step")
    chats = [p for p in second["collaboration"]["board"] if p.get("channel") == "chat"]
    assert len(chats) == 2 and all(p["audience"] == ["A02", "A05"] for p in chats)
    assert second["events"][1]["view"]["task"] is None
    run.send("break")
    third = run.send("step")
    assert third["ledger"]["requests"] == 16
    assert third["events"][1]["status"] == "resting"
    assert not any(p.get("channel") for p in third["events"][0]["view"]["posts"])
    assert run.send("assign", "返岗验算", target="A02")["collaboration"]["resting"] == {"A05": 1}
    run.send("rest", expected=409)
    fourth = run.send("step")
    assert fourth["events"][1]["action"]["kind"] == "TEST"
    assert len([p for p in fourth["events"][1]["view"]["posts"] if p.get("channel")]) == 2
    assert fourth["events"][4]["request"] is None
    run.send("work")
    assert not any(p.get("channel") for p in run.send("step")["events"][1]["view"]["posts"])


def test_quiet_break_meeting_and_comments(client):
    run = Run(client, schedule="event", profiles={"A02": {"blocked": ["SPEAK"]}})
    assert len(run.send("rest")["collaboration"]["resting"]) == 6
    state = run.send("step")
    assert state["ledger"]["requests"] == 0
    assert all(e["status"] == "resting" for e in state["events"])
    assert not run.send("meet")["collaboration"]["resting"]
    run.send("break", expected=409)
    speeches = run.send("step")["collaboration"]["meetings"][0]["speeches"]
    comment = speeches[1]
    assert "plan" not in comment and "score" not in comment
    run.send("decide", proposal=comment["seq"], expected=409)
    run.send("decide", proposal=speeches[0]["seq"])
    assert not run.read()["collaboration"]["resting"]
    run.send("rest")
    run.send("step")
    run.send("work")
    assert all(e["view"]["resumed"] for e in run.send("step")["events"])


def test_blocked_action_cannot_be_forged(client):
    class Forbidden:
        def __init__(self, scene):
            pass

        async def decide(self, view):
            return {"kind": "POST", "text": "越权发布"}

    client.app.state.controller.gateway = Forbidden
    run = Run(
        client,
        members=2,
        profiles={
            "A01": {"blocked": ["POST"]},
            "A02": {"blocked": ["POST", "SAVE", "NOTE", "TEST", "WAIT"]},
        },
    )
    run.send("break", expected=409)
    state = run.send("step")
    assert state["ledger"]["requests"] == 1
    assert [e["status"] for e in state["events"]] == ["invalid", "blocked"]
    assert not state["collaboration"]["board"]


def test_legacy_interrupted_meeting_keeps_reserved_view(client):
    """模拟 0.5 会议第一份请求已结算后中断。恢复时原动作列表和账目都应保留。"""
    from app.core.contracts import Command, Config
    from app.core.world import World
    from app.scenarios import scene_for

    run = Run(client, members=2)
    rid = run.read()["id"]
    store = client.app.state.controller.store
    cfg = run.read()["config"]
    for field in ("allow_chat", "chat_rounds", "profiles"):
        del cfg[field]
    with store.db(True) as db:
        db.execute("UPDATE runs SET config=? WHERE id=?", (json.dumps(cfg), rid))
    opened = run.send("meet")
    store.command(rid, Command(op="step", key="before-update", version=opened["version"]), False)
    _, snapshot = store.snapshot(rid, prepare=True)
    view = World(Config(**cfg), scene_for("T1"), snapshot).views()["A01"]
    assert view["tools"] == ["SPEAK", "WAIT"]
    request = store.reserve(rid, 1, "A01", view)["request"]
    store.settle(request, "ok", {"kind": "WAIT"}, 3)
    store.fail(rid)
    state = run.send("step")
    assert state["events"][0]["request"] == request
    assert state["ledger"]["requests"] == 2
    assert state["events"][1]["view"]["tools"] == ["SPEAK", "WAIT"]
    assert state["config"] == cfg


def test_chat_permission_and_unsupported_assignment(client):
    run = Run(
        client,
        members=2,
        allow_chat=True,
        profiles={
            "A01": {"blocked": ["CHAT"]},
            "A02": {"blocked": ["POST", "SAVE", "NOTE", "TEST", "WAIT"]},
        },
    )
    run.send("assign", target="A02", expected=409)
    run.send("rest")
    state = run.send("step")
    assert state["ledger"]["requests"] == 1
    assert state["events"][0]["request"] is None
    assert state["events"][1]["action"]["kind"] == "CHAT"
