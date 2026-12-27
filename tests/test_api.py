"""通过真实 ASGI 接口验证版本、幂等、推进控制、手工试算和导出。"""

from time import monotonic, sleep

from fastapi.testclient import TestClient

from app.api import create_api


def test_lifecycle(tmp_path):
    with TestClient(create_api(tmp_path / "world.db")) as client:
        assert client.post("/api/runs", json={"members": 7}).status_code == 422
        assert client.post("/api/runs", json={"case": "unknown"}).status_code == 422
        assert (
            client.post("/api/runs", json={}, headers={"origin": "https://other.invalid"}).status_code
            == 403
        )
        rid = client.post("/api/runs", json={"limit": 3}).json()["id"]
        url = f"/api/runs/{rid}"

        def send(op, version, key):
            return client.post(
                url + "/commands", json={"op": op, "version": version, "key": key, "interval": 4.0}
            )

        assert send("step", 0, "k1").json()["turn"] == 1
        assert send("step", 0, "k1").json()["turn"] == 1
        assert send("step", 0, "stale").status_code == 409
        assert send("stop", 2, "k1").status_code == 409
        assert client.get(url + "?turn=3").status_code == 404
        data = client.get(url).json()
        plan = data["task"]["initial"]
        assert client.post(url + "/check", json={"plan": plan}).json()["total"] == 797
        assert client.post(url + "/check", json={"plan": []}).status_code == 422
        assert client.get(url).json() == data
        assert send("start", data["version"], "k2").status_code == 200
        until = monotonic() + 4
        while (head := client.get(url + "/head").json())["turn"] < 2:
            assert monotonic() < until
            sleep(0.01)
        assert send("pause", head["version"], "k3").json()["phase"] == "paused"
        assert send("stop", client.get(url + "/head").json()["version"], "k4").json()["phase"] == "done"
        assert client.get(url + "/export").content.startswith(b"PK")
        assert [e["seq"] for e in client.get(url + "/events?after=3&limit=4").json()] == [4, 5, 6, 7]
        assert client.get(url + "/events?actor=A02&after=6").json()[0]["seq"] == 8
        assert client.get(url + "?turn=1").json()["ledger"]["spent"] == 12


def test_demo_only_once(tmp_path):
    for _ in range(2):
        with TestClient(create_api(tmp_path / "demo.db", demo=True)) as client:
            runs = client.get("/api/runs").json()
            assert len(runs) == 1
            assert client.get("/api/runs/" + runs[0]["id"]).json()["ledger"]["requests"] == 18


def test_running_world_exclusive(tmp_path):
    with TestClient(create_api(tmp_path / "lab.db")) as client:
        first, second = [client.post("/api/runs", json={}).json()["id"] for _ in range(2)]
        cmd = {"op": "start", "version": 0, "key": "run", "interval": 10}
        assert client.post(f"/api/runs/{first}/commands", json=cmd).status_code == 200
        assert client.post(f"/api/runs/{second}/commands", json=cmd).status_code == 409
        assert client.get(f"/api/runs/{second}").json()["turn"] == 0
