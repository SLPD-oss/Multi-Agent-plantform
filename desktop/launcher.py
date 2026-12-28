"""打包入口。窗口模式不要求用户打开命令行，启动失败时给出本机提示。"""

import logging
import multiprocessing
import os
import sys
import tempfile
from pathlib import Path


def show_error(message):
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, message, "Agent Lab", 0x10)
    elif sys.platform == "darwin":
        from AppKit import NSAlert

        alert = NSAlert.alloc().init()
        alert.setMessageText_("Agent Lab")
        alert.setInformativeText_(message)
        alert.runModal()
    else:
        print(message, file=sys.stderr)


def main():
    # 检查模式必须显式指定，数据路径强制隔离，永远不推进用户的实验。
    check = os.environ.get("AGENT_LAB_CHECK") if "--smoke-test" in sys.argv else None
    headless = "--server-check" in sys.argv
    report = Path(check) if check else None
    try:
        if not sys.stdout:
            sys.stdout = open(os.devnull, "w", encoding="utf-8")  # noqa: SIM115  窗口程序需要进程级标准流。
        if not sys.stderr:
            sys.stderr = open(os.devnull, "w", encoding="utf-8")  # noqa: SIM115  窗口程序需要进程级标准流。
        from app.desktop import local_server, window
        from app.server import directory

        if report or headless:
            with tempfile.TemporaryDirectory() as tmp, local_server(Path(tmp)) as url:
                if headless:
                    # 本机无桌面运行器时供打包测试连接，通过标准输入显式通知退出。
                    print(url, flush=True)
                    sys.stdin.readline()
                else:
                    window(url, report)
            return
        data = directory()
        data.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(filename=data / "desktop.log", level=logging.WARNING, encoding="utf-8")
        with local_server(data) as url:
            window(url)
    except Exception as exc:
        logging.getLogger(__name__).exception("桌面应用启动或运行失败")
        if report or headless:
            if report and not report.exists():
                # 只记录包内缺失的模块或文件名，不上传本机路径与工作区内容。
                detail = getattr(exc, "name", None) or Path(getattr(exc, "filename", "") or "").name
                report.write_text(type(exc).__name__ + " " + str(detail), encoding="utf-8")
            raise SystemExit(1) from exc
        message = (
            str(exc)
            if isinstance(exc, RuntimeError)
            else "启动失败，请检查用户主目录 .agent-lab 下的 desktop.log。"
        )
        if sys.platform == "win32":
            message += "\n若窗口无法显示，请检查 Microsoft Edge WebView2 运行时是否已安装。"
        show_error(message)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
