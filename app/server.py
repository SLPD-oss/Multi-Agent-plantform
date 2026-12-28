"""本机入口。只启动一个 Uvicorn 进程，控制器独立于页面刷新。"""

import os
from contextlib import contextmanager
from pathlib import Path

from fastapi.staticfiles import StaticFiles
from filelock import FileLock, Timeout
from nicegui import ui

from app.api import create_api

WEB = Path(__file__).parent / "web"


class Lab(ui.element, component="web/lab.js"):
    """通过 NiceGUI 注册本地 Vue 组件，提供办公室场景、详情与时间轴。"""


def directory():
    return Path(os.environ.get("AGENT_LAB_DATA", Path.home() / ".agent-lab")).resolve()


@contextmanager
def exclusive(data_dir):
    """先独占数据目录，再让 Store 进行断点恢复。防止重复启动误暂停正在运行的实验。"""
    data_dir.mkdir(parents=True, exist_ok=True)
    lock = FileLock(data_dir / "app.lock", timeout=0)
    try:
        lock.acquire()
    except Timeout as exc:
        raise RuntimeError("此数据目录的 Agent Lab 已运行，请切换到已有窗口。") from exc
    try:
        yield
    finally:
        lock.release()


def build(data_dir):
    server = create_api(data_dir / "lab.sqlite3", demo=True)
    server.mount("/assets", StaticFiles(directory=WEB), name="assets")

    @ui.page("/")
    def index():
        ui.add_head_html('<link rel="stylesheet" href="/assets/lab.css">')
        Lab()

    ui.run_with(
        server,
        title="Agent Lab · 多智能体实验室",
        language="zh-CN",
        dark=True,
        tailwind=False,
        show_welcome_message=False,
        favicon=WEB / "mark.svg",
    )
    return server
