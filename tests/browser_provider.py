"""可选的 M1 浏览器验收。独立进程替换服务商传输层，网页端也只放行临时本机端口。"""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from app import server
from app.api import create_api
from app.desktop import local_server
from tests.test_deepseek import KEY, FixtureAPI

if __name__ == "__main__":
    api = FixtureAPI()
    server.create_api = lambda path, demo: create_api(path, demo, provider=api.gateway)
    shots = os.getenv("AGENT_LAB_SHOTS")
    with TemporaryDirectory() as d, local_server(Path(d)) as url, sync_playwright() as w:
        browser = w.chromium.launch(executable_path=os.getenv("AGENT_LAB_CHROMIUM") or None)
        page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
        page.set_default_timeout(7000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.route(
            "**/*",
            lambda route: (
                route.continue_() if route.request.url.startswith(url + "/") else route.abort()
            ),
        )
        page.goto(url)

        def click(label):
            page.get_by_text(label, exact=True).first.click()

        def shot(name):
            page.mouse.move(12, 20)
            if shots:
                page.screenshot(path=Path(shots) / ("Test-" + name + ".png"))

        # 只给本机测试服务输入固定的测试字符串，模拟一次取消和一次明确确认。
        page.locator(".provider-link").click()
        page.get_by_label("DeepSeek API Key").fill(KEY)
        click("连接并查余额")
        expect(page.get_by_text("单人试跑", exact=True)).to_be_visible()
        shot("connect")
        click("单人试跑")
        for index, value in enumerate(["0.5", "2", "6", "1", "1024", "2025-01-01"]):
            page.locator(".pricing input").nth(index).fill(value)
        shot("draft")
        click("创建实验")
        expect(page.locator(".provider-link")).to_contain_text("DeepSeek")
        page.get_by_title("单步", exact=True).click()
        shot("consent")
        click("取消")
        assert not api.views
        page.get_by_title("单步", exact=True).click()
        click("确认联网并付费")
        expect(page.locator(".meter")).to_contain_text("0.0075")
        page.locator(".provider-link").click()
        expect(page.locator(".charge")).to_have_count(1)
        expect(page.locator(".model-panel")).to_contain_text("已知估算 0.0075")
        page.get_by_label("按轮次筛选账单").fill("2")
        expect(page.locator(".charge")).to_have_count(0)
        page.get_by_label("按轮次筛选账单").fill("1")
        page.locator(".charge summary").click()
        page.locator(".suite-page").evaluate("el=>el.scrollTop=el.scrollHeight")
        page.wait_for_timeout(400)
        shot("usage")
        page.get_by_label("实付 CNY").fill("0.0075")
        click("核对实付")
        click("确认入账")
        expect(page.locator(".charge summary")).to_contain_text("实付 0.0075")
        assert len(api.views) == 1 and KEY not in page.content()
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.locator(".bureau-dialog").evaluate("el=>el.scrollWidth<=el.clientWidth")
        shot("mobile")
        assert not errors, errors
        print("PASS: browser stub, preflight cancel, one dispatch, usage and reconciliation")
        browser.close()
