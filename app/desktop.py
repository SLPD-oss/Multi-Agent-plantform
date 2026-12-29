"""桌面容器。主线程创建系统窗口，后台线程只监听当前计算机的随机本地端口。"""

import json
import socket
import sys
import threading
import time
from contextlib import contextmanager
from io import BytesIO
from urllib.request import ProxyHandler, build_opener
from zipfile import ZipFile

import uvicorn

from app.server import build, exclusive


@contextmanager
def local_server(data_dir):
    """先绑定再启动，避免检查空闲端口后被其他程序抢占。窗口退出时等待账本结算。"""
    with exclusive(data_dir), socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        config = uvicorn.Config(
            build(data_dir),
            log_config=None,
            access_log=False,
            loop="asyncio",
            host="127.0.0.1",
            port=0,
            workers=1,
            http="h11",
            ws="websockets-sansio",
            timeout_graceful_shutdown=10,
        )
        server = uvicorn.Server(config)
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, name="lab-http", daemon=True
        )
        thread.start()
        try:
            deadline = time.monotonic() + 60
            while not server.started:
                if not thread.is_alive() or time.monotonic() > deadline:
                    raise RuntimeError("实验服务未能正常启动，请检查数据目录权限和启动日志。")
                time.sleep(0.05)
            yield f"http://127.0.0.1:{sock.getsockname()[1]}"
        finally:
            server.should_exit = True
            # 下班先封闭队列，再给已送出的最长 60 秒请求留出结算时间。
            thread.join(timeout=80)
            if thread.is_alive():
                raise RuntimeError("服务关闭超时，请在下次启动时核对实验账本。")


def check_export(base):
    """验收程序只在独立临时库中运行，使用本机连接读取最新回执及归档。"""
    client = build_opener(ProxyHandler({}))

    def get(path):
        with client.open(base + path, timeout=8) as response:
            return response.read()

    rid = json.loads(get("/api/runs"))[0]["id"]
    path = "/api/runs/" + rid
    snapshot = json.loads(get(path))
    if snapshot["turn"] != 4 or snapshot["ledger"]["requests"] != 24:
        raise RuntimeError("单步后的轮次或请求数不符")
    with ZipFile(BytesIO(get(path + "/export"))) as archive:
        if len(archive.read("events.jsonl").splitlines()) != 24 or archive.testzip():
            raise RuntimeError("导出记录不完整")


def window(base, report=None):
    """仅在桌面启动时载入系统 WebView。允许下载研究者主动选择的本机 ZIP。"""
    import webview

    webview.settings["ALLOW_DOWNLOADS"] = True
    win = webview.create_window(
        "Agent Lab · 多智能体实验室",
        base + "/",
        width=1280,
        height=820,
        min_size=(850, 600),
        background_color="#11151D",
        text_select=True,
    )
    checks = []

    def verify():
        # 仅供安装包验收。实际操作 DOM，覆盖本地资源、JS 执行和前后端交互。
        def wait_for(expression):
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                if win.evaluate_js(expression):
                    return
                time.sleep(0.2)
            raise RuntimeError("窗口未达到预期状态")

        try:
            wait_for("document.querySelectorAll('.person').length === 6")
            checks.append("members")
            wait_for("Array.from(document.images).every(img => img.complete && img.naturalWidth > 0)")
            checks.append("assets")
            # 只打开本机状态，不读取系统密钥，也不向服务商发请求。
            win.evaluate_js("document.querySelector('.provider-link').click()")
            wait_for("!!document.querySelector('.model-panel input[type=password]')")
            win.evaluate_js("document.querySelector('.dialog .close').click()")
            wait_for("!document.querySelector('.dialog')")
            # 在最终安装包中核对 5 条历史公开留言，以及 WebKit/WebView2 对会议室图片的解码。
            win.evaluate_js("document.querySelector('.wall').click()")
            wait_for("document.querySelectorAll('.board-list .paper').length === 5")
            checks.append("board")
            win.evaluate_js("document.querySelector('.dialog .close').click()")
            wait_for("!document.querySelector('.dialog')")
            win.evaluate_js("document.querySelector('.rooms button:last-child').click()")
            # 切换镜头后会议室应为空，全员留在办公室。写入议题并真实召集，不能靠切换镜头入座。
            wait_for(
                "!!document.querySelector('.large[data-camera=meeting]') && "
                "document.querySelectorAll('.large .person').length === 0 && "
                "document.querySelectorAll('[data-camera=office] .person').length === 6"
            )
            win.evaluate_js(
                "(() => {const input = document.querySelector('.conference textarea'); "
                "input.value = '核对配送方案'; "
                "return input.dispatchEvent(new Event('input', {bubbles:true}));})()"
            )
            wait_for("!!document.querySelector('.conference .primary:not(:disabled)')")
            win.evaluate_js("document.querySelector('.conference .primary').click()")
            wait_for("document.querySelectorAll('.attendees button').length === 6")
            wait_for(
                "document.querySelectorAll('.large .person.seated').length === 6 && "
                "!!document.querySelector('.tv.onair')"
            )
            wait_for("Array.from(document.images).every(img => img.complete && img.naturalWidth > 0)")
            # 本地模块必须在两个平台的原生内核中加载，确保电视及全部桌面道具已渲染。
            # 逐席核对原生内核中的坐姿分层，旧版整身站姿不能同时挂在会议按钮里。
            wait_for("document.querySelectorAll('.desk-item').length === 6")
            wait_for(
                "Array.from(document.querySelectorAll('.person')).every(p => "
                "p.querySelector('.head-crop image') && !p.querySelector('.body-art') && "
                "p.querySelectorAll('.arm').length===2 && p.querySelectorAll('.hand').length===2)"
            )
            wait_for("!!document.querySelector('.tv .portrait')")
            win.evaluate_js("document.querySelector('.tv').click()")
            wait_for("!!document.querySelector('.look-preview .portrait')")
            win.evaluate_js("document.querySelector('.dialog .close').click()")
            wait_for("!document.querySelector('.dialog')")
            checks.append("meeting")
            # 在已到齐的会议中单步收集六人意见。切回办公室后，从侧栏核实请求总数。
            wait_for("!!document.querySelector('.playbar .transport:not(:disabled)')")
            win.evaluate_js("document.querySelector('.playbar .transport').click()")
            wait_for("document.querySelectorAll('.speech').length === 6")
            win.evaluate_js("document.querySelector('.rooms button:first-child').click()")
            wait_for("document.querySelectorAll('.rowbtn').length === 6")
            wait_for("document.querySelectorAll('[data-camera=meeting] .person.seated').length === 6")
            wait_for("document.querySelector('.meter')?.textContent.includes('24 ')")
            checks.append("step")
            check_export(base)
            checks.append("export")
        except Exception as exc:  # noqa: BLE001  原生窗口回调异常必须反馈给验收程序。
            checks.append(type(exc).__name__)
        finally:
            report.write_text(json.dumps(checks), encoding="utf-8")
            win.destroy()

    webview.start(
        func=verify if report else None, gui="edgechromium" if sys.platform == "win32" else "cocoa"
    )
    if report and checks != ["members", "assets", "board", "meeting", "step", "export"]:
        raise RuntimeError("桌面窗口验收未通过")
