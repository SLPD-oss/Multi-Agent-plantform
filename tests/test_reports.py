"""用临时 Git 仓库模拟暂存、提交和旧版补档，绝不改动工作区的提交历史。"""

import subprocess
from pathlib import Path

import pytest

from scripts.check_reports import REPORTS, check


def git(*args):
    subprocess.run(["git", *args], check=True)


def commit():
    git(
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.org",
        "commit",
        "--no-gpg-sign",
        "-m",
        "test",
    )


def add(version, names):
    folder = Path("reports", version)
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        content = f"# {version} {REPORTS[name]}\n" + ("中文核验内容" + name) * 18
        (folder / f"{name}.md").write_text(content, encoding="utf-8")
    git("add", "reports")


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    git("init", "-q")
    add("0.1", ["update", "fixes"])
    commit()
    for path, base in [("README.md", "reports/"), ("reports/README.md", "")]:
        links = [f"[{name}]({base}0.2/{name}.md)" for name in REPORTS]
        Path(path).write_text("\n".join(links), encoding="utf-8")
    git("add", ".")


@pytest.mark.parametrize("missing", REPORTS)
def test_missing_document(repo, missing):
    add("0.2", REPORTS.keys() - {missing})
    with pytest.raises(SystemExit, match="必须同时新增"):
        check("HEAD", staged=True)


def test_backfill_and_new_version(repo):
    add("0.1", ["code", "handover"])
    with pytest.raises(SystemExit, match="新版本目录"):
        check("HEAD", staged=True)
    add("0.2", REPORTS)
    # 只在工作区移除索引，暂存区和提交均应通过。
    Path("README.md").write_text("", encoding="utf-8")
    check("HEAD", staged=True)
    commit()
    check("HEAD^")
    git("add", "README.md")
    with pytest.raises(SystemExit, match="链接"):
        check("HEAD^", staged=True)


@pytest.mark.parametrize("action", ["edit", "delete"])
def test_previous_version_immutable(repo, action):
    add("0.2", REPORTS)
    path = Path("reports/0.1/update.md")
    if action == "edit":
        path.write_text("修改历史", encoding="utf-8")
    else:
        path.unlink()
    git("add", "reports")
    with pytest.raises(SystemExit, match="保留历史"):
        check("HEAD", staged=True)
