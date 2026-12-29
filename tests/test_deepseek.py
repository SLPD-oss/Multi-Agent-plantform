"""用本机传输替身覆盖协议、数据隔离和扣费边界。所有测试都禁用实际网络。"""

import asyncio
import json
import time
from io import BytesIO
from threading import Event
from uuid import uuid4
from zipfile import ZipFile

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api import create_api
from app.core import billing, deepseek
from app.core.contracts import Command, Config, LiveConfig
from app.core.deepseek import DeepSeek, decode
from app.core.store import Store

KEY = "sk-" + "Q" * 24
LIVE = {
    "model": "deepseek-fixture",
    "currency": "CNY",
    "price_date": "2025-01-01",
    "hit": "0.5",
    "miss": "2",
    "output": "6",
    "cap": "1",
}
LOCAL = {"X-Agent-Lab": "local"}
CONNECT = {"op": "connect", "secret": KEY}


def reply():
    return {
        "id": "provider-fixture",
        "model": LIVE["model"],
        "choices": [
            {
                "finish_reason": "stop",
                "message": {"content": '{"kind":"WAIT"}', "reasoning_content": "NEVER_SAVE"},
            }
        ],
        "usage": {
            "prompt_tokens": 3000,
            "prompt_cache_hit_tokens": 1000,
            "prompt_cache_miss_tokens": 2000,
            "completion_tokens": 500,
            "total_tokens": 3500,
        },
    }


class FixtureAPI:
    """只接受三个固定路径。每个测试可替换决策端、控制余额和并发时序。"""

    def __init__(self):
        self.requests = []
        self.views = []
        self.money = "50"
        self.answer = reply
        self.gate = None
        self.started = Event()
        self.gateway = DeepSeek(httpx.MockTransport(self.respond))

    async def respond(self, request):
        assert request.url.host == "api.deepseek.com" and request.url.scheme == "https"
        assert request.headers["authorization"] == "Bearer " + KEY
        path = request.url.path
        self.requests.append(path)
        if path == "/models":
            return httpx.Response(200, json={"data": [{"id": LIVE["model"]}, {"id": "other"}]})
        if path == "/user/balance":
            return httpx.Response(
                200,
                json={
                    "is_available": True,
                    "balance_infos": [
                        {
                            "currency": "CNY",
                            "total_balance": self.money,
                            "granted_balance": "1",
                            "topped_up_balance": "49",
                        }
                    ],
                },
            )
        assert request.method == "POST" and path == "/chat/completions"
        body = json.loads(request.content)
        assert body["response_format"] == {"type": "json_object"} and body["stream"] is False
        assert len(body["messages"]) == 2 and body["max_tokens"] == 1024
        self.views.append(json.loads(body["messages"][1]["content"]))
        if len(self.views) == 2:
            self.started.set()
        if self.gate:
            async with asyncio.timeout(5):
                while not self.gate.is_set():
                    await asyncio.sleep(0.005)
        answer = self.answer()
        if isinstance(answer, httpx.Response):
            return answer
        return httpx.Response(200, json=answer)


@pytest.fixture
def session(tmp_path):
    stub = FixtureAPI()
    path = tmp_path / "db"
    with TestClient(create_api(path, provider=stub.gateway), headers=LOCAL) as c:
        assert c.get("/api/provider").json()["connected"] is False and not stub.requests
        r = c.post("/api/provider", json=CONNECT)
        assert r.status_code == 200 and KEY not in r.text
        assert r.json()["models"] == [LIVE["model"]] and r.json()["balances"][0]["total_balance"] == "50"
        yield c, stub
    assert KEY.encode() not in path.read_bytes()
    assert b"NEVER_SAVE" not in path.read_bytes()


def create(c, live=LIVE, **kw):
    r = c.post("/api/runs", json={"live": live, **kw})
    assert r.status_code == 201, r.text
    return "/api/runs/" + r.json()["id"]


def command(c, path, op="step", paid=True, code=200):
    version = c.get(path + "/head").json()["version"]
    r = c.post(path + "/commands", json={"op": op, "key": uuid4().hex, "version": version, "paid": paid})
    assert r.status_code == code, r.text
    return r.json()


def settled(c, path):
    deadline = time.monotonic() + 6
    while time.monotonic() < deadline:
        if c.get(path + "/head").json()["phase"] in ("paused", "review", "done"):
            return c.get(path).json()
        time.sleep(0.01)
    pytest.fail("后台请求未结束")


def test_headers_offline_and_vault(tmp_path, monkeypatch):
    stub = FixtureAPI()
    vault = []

    def credentials(op, value=None):
        vault.append(op)
        if op == "load":
            return KEY

    monkeypatch.setattr(deepseek, "credentials", credentials)
    with TestClient(create_api(tmp_path / "db", provider=stub.gateway)) as c:
        assert c.post("/api/provider", json=CONNECT).status_code == 409
        assert (
            c.post(
                "/api/provider", json=CONNECT, headers={**LOCAL, "Origin": "https://other.invalid"}
            ).status_code
            == 403
        )
        c.headers.update(LOCAL)
        assert c.post("/api/runs", json={"live": LIVE}).status_code == 409
        path = create(c, live=None)
        command(c, path, paid=False)
        assert not stub.requests and not vault
        assert c.post("/api/provider", json={**CONNECT, "remember": True}).is_success
        assert c.post("/api/provider", json={"op": "disconnect"}).json()["connected"] is False
        assert c.post("/api/provider", json={"op": "restore"}).json()["connected"]
        bad = c.post("/api/provider", json={**CONNECT, "secret": KEY + " wrong"})
        assert bad.status_code == 409 and KEY not in bad.text
        assert not c.get("/api/provider").json()["connected"]
        assert c.post("/api/provider", json={"op": "forget"}).is_success
        assert vault == ["save", "load", "delete"]


def test_six_views_usage_export_and_readonly(session):
    c, stub = session
    path = create(c, limit=1, profiles={"A01": {"memo": "PRIVATE_FIXTURE", "blocked": ["NOTE"]}})
    command(c, path, paid=False, code=409)
    assert not stub.views
    command(c, path)
    data = settled(c, path)
    assert data["phase"] == "done" and len(stub.views) == 6
    for v in stub.views:
        assert v["round"] == 1 and "best" not in v and "live" not in v and "budget" not in v
        assert ("PRIVATE_FIXTURE" in json.dumps(v)) == (v["actor"] == "A01")
        assert ("NOTE" in v["tools"]) == (v["actor"] != "A01")
    assert all(e["action"] == {"kind": "WAIT"} for e in data["events"])
    bill = data["billing"]
    assert bill["estimated"] == "0.0450" and bill["verified"] is None and not bill["unknown"]
    assert all(
        i["estimate"] == "0.0075" and i["input"] == 3000 and i["miss"] == 2000 for i in bill["items"]
    )
    calls = len(stub.requests)
    assert c.get(path + "?turn=0").json()["round"] == 0
    assert c.get("/api/provider").headers["cache-control"] == "no-store"
    with ZipFile(BytesIO(c.get(path + "/export").content)) as z:
        entries = [json.loads(s) for s in z.read("ledger.jsonl").splitlines()]
        assert len(entries) == 6 and entries[0]["estimate"] == "0.0075"
        for name in z.namelist():
            assert not any(
                v in z.read(name)
                for v in [b"provider-fixture", b"NEVER_SAVE", KEY.encode(), b"PRIVATE_FIXTURE"]
            )
    assert len(stub.requests) == calls


@pytest.mark.parametrize("case", ["currency", "cap", "balance", "count", "sensitive", "bad_balance"])
def test_preflight_atomic(session, case):
    c, stub = session
    live = LIVE.copy()
    args = {}
    if case == "currency":
        live["currency"] = "USD"
    if case == "cap":
        live["cap"] = "0.000001"
    if case == "balance":
        stub.money = "0.000001"
    if case == "bad_balance":
        stub.money = "NaN"
    if case == "count":
        args["budget"] = 5
    if case == "sensitive":
        args["profiles"] = {"A06": {"memo": "sk-" + "X" * 18}}
    path = create(c, live, **args)
    command(c, path)
    data = settled(c, path)
    assert data["phase"] == "paused" and data["fault"] and not data["turn"]
    assert not stub.views and not data["billing"]["items"]


@pytest.mark.parametrize("case", ["http", "timeout", "usage", "split"])
def test_unknown_charge_and_manual_review(session, case):
    c, stub = session

    def fail():
        if case == "http":
            return httpx.Response(429, text=KEY)
        if case == "timeout":
            raise httpx.ReadTimeout(KEY)
        result = reply()
        if case == "usage":
            result.pop("usage")
        else:
            result["usage"].pop("prompt_cache_hit_tokens")
        return result

    stub.answer = fail
    stub.gate = Event()
    path = create(c, limit=1)
    command(c, path)
    assert stub.started.wait(3)
    stub.gate.set()
    data = settled(c, path)
    assert data["phase"] == "review" and data["billing"]["unknown"] == 2
    assert len(stub.views) == 2 and [e["status"] for e in data["events"][2:]] == ["unsent"] * 4
    assert KEY not in json.dumps(data)
    command(c, path, "resolve", code=409)
    for row in data["billing"]["items"]:
        op = {
            "version": data["version"],
            "request": row["request"],
            "actual": "0",
            "currency": "CNY",
            "confirmed": True,
        }
        for change in [{"currency": "USD"}, {"confirmed": False}, {"actual": ""}, {"version": 0}]:
            assert c.post(path + "/reconcile", json={**op, **change}).status_code in [409, 422]
        data = c.post(path + "/reconcile", json=op).json()
        assert c.post(path + "/reconcile", json={**op, "version": data["version"]}).status_code == 409
    assert data["phase"] == "done" and c.get(path).json()["billing"]["verified"] == "0"


def test_clockout_during_pair_and_no_silent_reconnect(session):
    c, stub = session
    stub.gate = Event()
    path = create(c)
    command(c, path, "start")
    assert stub.started.wait(3)
    assert c.post("/api/provider", json={"op": "disconnect"}).status_code == 409
    command(c, path, "clockout", False)
    stub.gate.set()
    data = settled(c, path)
    assert data["office"]["off"] and len(stub.views) == 2
    assert data["ledger"] == {"requests": 2, "spent": 2, "pending": 0}
    command(c, path, code=409)
    assert c.post("/api/provider", json={"op": "disconnect"}).is_success
    command(c, path, "clockin", False)
    command(c, path, code=409)
    assert len(stub.views) == 2


def test_invalid_action_is_not_wait_and_overrun_stops(session):
    c, stub = session
    result = reply()
    result["choices"][0]["message"]["content"] = '{"kind":"WAIT","actor":"A02"}'
    stub.answer = lambda: result
    path = create(c, members=1)
    command(c, path, "start")
    data = settled(c, path)
    assert data["events"][0]["status"] == "invalid" and data["billing"]["estimated"] == "0.0075"
    result = reply()
    result["usage"].update(completion_tokens=50000, total_tokens=53000)
    command(c, path, "start")
    data = settled(c, path)
    assert data["phase"] == "paused" and "预留" in data["fault"] and data["turn"] == 2


def test_no_duplicate_after_interrupted_commit(session, monkeypatch):
    c, stub = session
    path = create(c, members=1, limit=1, budget=1)
    store = c.app.state.controller.store
    with monkeypatch.context() as m:

        def crash(*_):
            raise RuntimeError

        m.setattr(store, "commit", crash)
        command(c, path)
        data = settled(c, path)
        assert data["phase"] == "paused" and data["turn"] == 0 and len(stub.views) == 1
    command(c, path)
    data = settled(c, path)
    assert data["phase"] == "done" and data["turn"] == 1 and len(stub.views) == 1


def test_recover_pending_drop_reserved(tmp_path):
    path = tmp_path / "db"
    store = Store(path)
    cfg = Config(live=LiveConfig(**LIVE), members=2)
    rid = store.create(cfg)
    store.command(rid, Command(op="step", version=0, key="test", paid=True), False)
    views = {"A01": {}, "A02": {}}
    batch = billing.reserve(store, rid, cfg.live, views, {key: {"messages": []} for key in views}, 1)
    assert billing.start(store, rid, batch["A01"]["request"])
    data = Store(path).read(rid)
    assert data["phase"] == "review" and len(data["billing"]["items"]) == 1
    assert data["billing"]["items"][0]["actor"] == "A01"


@pytest.mark.parametrize(
    "text",
    [
        '{"kind":"WAIT","kind":"WAIT"}',
        '{"kind":"NOTE","text":"bad","extra":1}',
        "[]",
        "null",
        '{"kind":"TEST","plan":NaN}',
    ],
)
def test_ambiguous_output(text):
    response = reply()
    response["choices"][0]["message"]["content"] = text
    assert decode(response, LiveConfig(**LIVE))[:2] == ("invalid", None)


def test_frozen_posts_next_turn_and_deterministic_scoring(session):
    """两名成员同轮发言互不可见。下一轮收到留言，验算仍由本地题面裁决。"""
    c, stub = session
    path = create(c, members=2, limit=2, budget=4)

    def answer():
        view = stub.views[-1]
        action = (
            {"kind": "POST", "text": view["actor"] + " 留言"}
            if view["round"] == 1
            else {"kind": "TEST", "plan": view["task"]["initial"]}
        )
        result = reply()
        result["choices"][0]["message"]["content"] = json.dumps(action)
        return result

    stub.answer = answer
    command(c, path)
    assert settled(c, path)["turn"] == 1 and all(not v["posts"] for v in stub.views)
    command(c, path)
    data = settled(c, path)
    assert len(stub.views) == 4 and all(len(v["posts"]) == 2 for v in stub.views[2:])
    assert data["best"]["plan"] == data["task"]["initial"] and data["best"]["round"] == 2


def test_actual_charge_overrides_estimate_for_next_round(session):
    c, stub = session
    path = create(c, members=1, limit=2)
    command(c, path)
    data = settled(c, path)
    row = data["billing"]["items"][0]
    assert c.post(
        path + "/reconcile",
        json={
            "request": row["request"],
            "version": data["version"],
            "currency": "CNY",
            "actual": "1",
            "confirmed": True,
        },
    ).is_success
    command(c, path)
    data = settled(c, path)
    assert len(stub.views) == 1 and data["turn"] == 1 and "预算" in data["fault"]
    assert data["billing"]["verified"] == "1" and data["billing"]["estimated"] == "0.0075"


def test_no_action_tools_no_request(session):
    c, stub = session
    path = create(c, members=1, profiles={"A01": {"blocked": ["POST", "NOTE", "TEST", "SAVE", "WAIT"]}})
    before = len(stub.requests)
    command(c, path)
    data = settled(c, path)
    assert len(stub.requests) == before and data["events"][0]["status"] == "blocked"
    assert data["billing"]["items"] == []
