"""比较发布前后的 Git 树，确认本次更新新增成对的中文报告。"""

import argparse
import re
import subprocess
import sys
from pathlib import Path


def git(*args):
    return subprocess.check_output(["git", *args], text=True, encoding="utf-8").strip()


def check(base, staged=False):
    # 本地检查暂存区，CI 检查已推送的提交。只认新报告，保留旧版审计记录。
    if not re.fullmatch(r"[A-Za-z0-9_./^~]+", base):
        raise SystemExit("基线不是合法的 Git 引用")
    target = ["--cached", base] if staged else [base, "HEAD"]
    files = git("diff", "--name-only", "--no-renames", "--diff-filter=A", *target).splitlines()
    pairs = {}
    for name in files:
        match = re.fullmatch(r"reports/([a-zA-Z0-9._-]+)/(update|fixes)\.md", name)
        if match:
            key, kind = match.groups()
            pairs.setdefault(key, set()).add(kind)
    if not pairs or any(kinds != {"update", "fixes"} for kinds in pairs.values()):
        raise SystemExit("每个版本必须同时新增 reports/<版本>/update.md 和 fixes.md")
    for version in pairs:
        for kind in ("update", "fixes"):
            path = Path("reports", version, kind + ".md").as_posix()
            text = git("show", (":" if staged else "HEAD:") + path)
            if len(text) < 100 or not re.search(r"[一-龥]", text) or version not in text:
                raise SystemExit(f"{path} 须包含版本号、中文说明与核验记录")
        print(f"报告齐全 {version}")


if __name__ == "__main__":
    # Windows 重定向输出时可能使用西文代码页。显式使用 UTF-8，避免中文验收结果写出失败。
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", nargs="?", default="HEAD^")
    parser.add_argument("--staged", action="store_true")
    args = parser.parse_args()
    check(args.base, args.staged)
