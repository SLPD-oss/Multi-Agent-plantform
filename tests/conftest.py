"""在 GitHub 检查页标出失败测试，便于无法下载日志时定位问题。"""

import os


def pytest_runtest_logreport(report):
    if not report.failed or os.environ.get("GITHUB_ACTIONS") != "true":
        return
    # 仅给出用例和异常类别，去掉参数、原始输入、本机路径和堆栈。
    error = getattr(getattr(report.longrepr, "reprcrash", None), "message", "")
    category = error.split(":", 1)[0]
    if not category.isidentifier():
        category = "AssertionError" if error.startswith("assert ") else "TestFailure"
    node = report.nodeid.split("[", 1)[0].replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    print(f"\n::error title=pytest {category}::{node} [{report.when}]")
