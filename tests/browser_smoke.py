"""真实本机界面冒烟验收。使用临时数据库和端口，所有非本机浏览器请求都会被拦截并判失败。"""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import urlopen
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright


def exercise(base: str, tmp: Path):
    errors = []
    external = []
    executable = os.getenv("AGENT_LAB_CHROMIUM")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=executable)
        context = browser.new_context(viewport={"width": 1440, "height": 900}, locale="zh-CN")

        def restrict(route):
            if route.request.url.startswith(base + "/"):
                route.continue_()
            else:
                external.append(route.request.url)
                route.abort()

        context.route("**/*", restrict)
        page = context.new_page()
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.set_default_timeout(6000)
        page.goto(base)
        expect(page.locator(".rowbtn")).to_have_count(6)
        expect(page.locator(".person")).to_have_count(6)
        expect(page.locator(".phase")).to_contain_text("03")
        page.evaluate("Promise.all([...document.images].map(image => image.decode()))")

        def capture(name):
            if os.getenv("AGENT_LAB_SHOTS"):
                page.screenshot(path=str(Path(os.environ["AGENT_LAB_SHOTS"]) / name))

        capture("AgentLab-Office.png")
        page.get_by_title("夜间场景").click()
        expect(page.locator(".room")).to_have_attribute("src", "/assets/office/office-night.png")
        page.locator(".room").evaluate("(img)=>img.decode()")
        page.locator("nav button").nth(1).click()
        page.locator(".matrix tbody tr").last.locator("td button").nth(1).click()
        expect(page.locator(".receipt")).to_contain_text("797")
        expect(page.locator(".detail")).to_contain_text("第 01 轮")
        page.locator(".receipt button").click()
        expect(page.locator(".estimate")).to_contain_text("797")
        capture("AgentLab-Receipt.png")
        page.get_by_label("北仓甲区").fill("-5")
        page.get_by_text("验算方案", exact=True).click()
        expect(page.locator(".estimate")).to_contain_text("第 1 行第 1 列")
        page.get_by_text("恢复初案").click()
        page.get_by_text("返回最新", exact=False).click()
        page.locator("nav button").first.click()
        page.locator(".back").click()
        page.get_by_label("查看 A06").click()
        expect(page.locator(".receipt")).to_contain_text("755")
        page.mouse.move(10, 20)
        capture("AgentLab-Inspector.png")
        page.get_by_text("新建实验", exact=False).click()
        page.locator("form input").first.fill("浏览器验收")
        page.get_by_text("创建实验", exact=True).click()
        expect(page.locator(".phase")).to_contain_text("就绪")
        expect(page.locator(".meter")).to_contain_text("0 次请求")
        page.get_by_label("单步").click()
        expect(page.locator(".meter")).to_contain_text("6 次请求")
        page.get_by_label("连续运行", exact=True).click()
        expect(page.locator(".phase")).to_contain_text("运行中")
        expect(page.locator(".meter")).to_contain_text("12 次请求")
        page.get_by_label("暂停", exact=True).click()
        expect(page.locator(".phase")).to_contain_text("已暂停")
        # 刷新和查看历史不能增加网关请求。
        page.reload()
        expect(page.locator(".meter")).to_contain_text("12 次请求")
        page.get_by_label("回放轮次").press("ArrowLeft")
        expect(page.locator(".phase")).to_contain_text("历史回放")
        expect(page.locator(".meter")).to_contain_text("12 次请求")
        with page.expect_download() as info:
            page.locator("a[download]").click()
        info.value.save_as(tmp / "archive.zip")
        with ZipFile(tmp / "archive.zip") as z:
            assert len(z.read("events.jsonl").splitlines()) == 12
        page.get_by_text("返回最新", exact=False).click()
        page.get_by_label("结束实验").click()
        page.get_by_text("确认结束").click()
        expect(page.locator(".phase")).to_contain_text("已结束")
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.locator(".lab").evaluate("el=>el.scrollWidth<=el.clientWidth")
        page.get_by_title("切换实验").click()
        page.locator(".runitem").last.click()
        expect(page.locator(".phase")).to_contain_text("03")
        assert not external, external
        assert not errors, errors
        print(
            "PASS",
            browser.version,
            "六人办公室、历史验算、单步、连续、暂停、刷新、导出、结束、切换、窄屏，外部请求 0",
        )
        browser.close()


def main():
    with TemporaryDirectory() as tmp, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
        base = "http://127.0.0.1:" + port
        sock.close()
        env = dict(os.environ, AGENT_LAB_DATA=tmp, AGENT_LAB_PORT=port)
        server = subprocess.Popen([sys.executable, "-m", "app"], env=env)
        try:
            for _ in range(200):
                if server.poll() is not None:
                    raise RuntimeError("服务启动失败")
                try:
                    with urlopen(base + "/api/runs", timeout=1):
                        break
                except URLError:
                    time.sleep(0.1)
            exercise(base, Path(tmp))
        finally:
            server.terminate()
            server.wait(timeout=20)


if __name__ == "__main__":
    # Windows 重定向输出时可能使用西文代码页。显式使用 UTF-8，避免中文验收结果写出失败。
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
