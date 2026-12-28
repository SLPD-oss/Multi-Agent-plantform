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
