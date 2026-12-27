"""本机入口。只启动一个 Uvicorn 进程，控制器独立于页面刷新。"""

import os
from pathlib import Path

import uvicorn
from fastapi.staticfiles import StaticFiles
from nicegui import ui

from app.api import create_api

WEB = Path(__file__).parent / "web"


class Lab(ui.element, component="web/lab.js"):
    """通过 NiceGUI 注册本地 Vue 组件，提供办公室场景、详情与时间轴。"""


def build():
    data_dir = Path(os.environ.get("AGENT_LAB_DATA", Path.home() / ".agent-lab"))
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


if __name__ == "__main__":
    uvicorn.run(
        build(),
        host="127.0.0.1",
        port=int(os.environ.get("AGENT_LAB_PORT", "8765")),
        workers=1,
        access_log=False,
    )
