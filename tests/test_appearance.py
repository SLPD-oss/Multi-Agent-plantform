"""桌面端重开端口后仍沿用所选外观，形象不能进入实验数据或成为成员。"""

from io import BytesIO
from zipfile import ZipFile

from fastapi.testclient import TestClient

from app.api import create_api


def test_appearance_is_local_and_independent(tmp_path):
    path = tmp_path / "lab.sqlite3"
    outfit = {"hair": 4, "skin": 2, "shirt": 3, "glasses": False, "style": 3}
    with TestClient(create_api(path, demo=True)) as api:
        url = "/api/runs/" + api.get("/api/runs").json()[0]["id"]
        before = api.get(url).json()
        result = api.post("/api/appearance", json=outfit)
        assert result.status_code == 200 and result.json() == outfit
        assert before == api.get(url).json()
        assert before["config"]["members"] == 6
        # 新形象不创建命令，也不能进入实验包。
        with ZipFile(BytesIO(api.get(url + "/export").content)) as archive:
            for name in archive.namelist():
                assert "appearance" not in name
                assert b'"glasses"' not in archive.read(name)
    with TestClient(create_api(path)) as api:
        assert api.get("/api/appearance").json() == outfit
        assert api.get(url).json() == before
    with TestClient(create_api(tmp_path / "other.sqlite3")) as other:
        assert other.get("/api/appearance").json() != outfit


def test_invalid_appearance_does_not_replace_saved_options(tmp_path):
    with TestClient(create_api(tmp_path / "lab.sqlite3")) as api:
        url = "/api/appearance"
        outfit = api.post(url, json={"shirt": 3}).json()
        for invalid in [
            {"style": 5},
            {"skin": 5},
            {"hair": -1},
            {"shirt": 6},
            {"glasses": "yes"},
            {"role": "leader"},
            {"members": 7},
            {"photo": "https://example.invalid"},
        ]:
            assert api.post(url, json=invalid).status_code == 422
        assert api.post(url, json={}, headers={"origin": "https://example.invalid"}).status_code == 403
        assert api.get(url).json() == outfit
        # 损坏的本机偏好可以通过编辑器重置。
        (tmp_path / "lab.appearance.json").write_bytes(b"{")
        assert api.get(url).json()["shirt"] == 0
        assert api.post(url, json=outfit).json() == outfit
