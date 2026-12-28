"""在暂存区或 CI 的 Git 树中核对每次更新随附的四份中文报告。"""

import argparse
import re
import subprocess
import sys

REPORTS = {
    "update": "更新报告",
    "fixes": "问题修复报告",
    "code": "代码解释报告",
    "handover": "项目承接文档",
}
PATH = re.compile(r"reports/([a-zA-Z0-9._-]+)/(update|fixes|code|handover)\.md")


def git(*args):
    return subprocess.check_output(["git", *args], text=True, encoding="utf-8").strip()


def check(base, staged=False):
    # 同一逻辑读暂存区或目标提交，未暂存的草稿不能让发布检查误通过。
    if not re.fullmatch(r"[A-Za-z0-9_./^~]+", base):
        raise SystemExit("基线不是合法的 Git 引用")
    target = ["--cached", base] if staged else [base, "HEAD"]
    prefix = ":" if staged else "HEAD:"
    changed = git("diff", "--name-status", "--no-renames", *target, "--", "reports")
    additions = {}
    for line in changed.splitlines():
        status, name = line.split("\t", 1)
        if match := PATH.fullmatch(name):
            version, kind = match.groups()
            if status != "A":
                raise SystemExit(f"请保留历史报告 {name}，另建修订目录")
            additions.setdefault(version, set()).add(kind)

    # 初次迁移允许旧版从两份补至四份。补档不能替代本次更新，完成后旧文件同样只读。
    previous = set(git("ls-tree", "-r", "--name-only", base, "--", "reports").splitlines())
    fresh = []
    for version, kinds in additions.items():
        folder = f"reports/{version}/"
        old = {kind for kind in REPORTS if folder + kind + ".md" in previous}
        if not old and kinds == REPORTS.keys():
            fresh.append(version)
        elif old != {"update", "fixes"} or kinds != {"code", "handover"}:
            raise SystemExit(f"{version} 必须同时新增 update.md、fixes.md、code.md、handover.md")
        bodies = set()
        for kind in sorted(kinds):
            path = folder + kind + ".md"
            text = git("show", prefix + path)
            title, _, body = text.partition("\n")
            if version not in title or REPORTS[kind] not in title or len(body.strip()) < 100:
                raise SystemExit(f"{path} 标题须含版本号和“{REPORTS[kind]}”，正文至少 100 字符")
            if not re.search(r"[一-龥]", body) or body.strip() in bodies:
                raise SystemExit(f"{path} 须提供独立的中文正文")
            bodies.add(body.strip())
        print(f"报告齐全 {version}")
    if not fresh:
        raise SystemExit("本次更新须在新版本目录中同时新增四份报告")
    readme = git("show", prefix + "README.md")
    index = git("show", prefix + "reports/README.md")
    for version in fresh:
        for kind in REPORTS:
            rel = f"{version}/{kind}.md"
            if f"({rel})" not in index:
                raise SystemExit(f"请在 reports/README.md 中登记 {rel}")
    if not any(all(f"(reports/{v}/{k}.md)" in readme for k in REPORTS) for v in fresh):
        raise SystemExit("请在 README.md 中链接本次最新的四份报告")


if __name__ == "__main__":
    # Windows 重定向输出时可能使用西文代码页。显式使用 UTF-8，避免中文验收结果写出失败。
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", nargs="?", default="HEAD^")
    parser.add_argument("--staged", action="store_true")
    args = parser.parse_args()
    check(args.base, args.staged)
