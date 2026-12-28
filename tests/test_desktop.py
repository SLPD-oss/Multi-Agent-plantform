"""验证桌面与源码两种启动方式的数据互斥、随机端口及关闭流程。"""

import json
import socket
import tomllib
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener

import pytest

from app import __version__
from app.core.store import Store
from app.desktop import check_export, local_server
from app.server import exclusive


def test_application_version():
    spec = Path(__file__).resolve().parents[1] / "pyproject.toml"
    assert tomllib.loads(spec.read_text(encoding="utf-8"))["project"]["version"] == __version__


def test_desktop_single_instance(tmp_path):
    data = tmp_path / "实验资料"
    with exclusive(data), pytest.raises(RuntimeError, match="已运行"), exclusive(data):
        pytest.fail("重复打开同一数据目录")
    with exclusive(data):
        assert data.is_dir()


def test_desktop_server(tmp_path):
    # 真实 HTTP 连接。退出窗口后端口释放，已提交的轮次仍然保留。
    client = build_opener(ProxyHandler({}))
    with local_server(tmp_path) as base:
        url = urlsplit(base)
        assert url.hostname == "127.0.0.1" and url.port
        with client.open(base + "/api/runs", timeout=10) as response:
            rid = json.loads(response.read())[0]["id"]
        with client.open(base + "/api/runs/" + rid + "/head", timeout=10) as response:
            version = json.loads(response.read())["version"]
        command = {"key": "desktop-step", "version": version, "op": "step"}
        with client.open(
            Request(
                base + "/api/runs/" + rid + "/commands",
                data=json.dumps(command).encode(),
                headers={"Content-Type": "application/json"},
            ),
            timeout=10,
        ) as response:
            assert response.status == 200
        check_export(base)
    with socket.socket() as sock:
        sock.settimeout(2)
        assert sock.connect_ex((url.hostname, url.port)) != 0
    assert Store(tmp_path / "lab.sqlite3").head(rid)["turn"] == 4
