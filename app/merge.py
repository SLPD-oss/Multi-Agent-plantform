"""离线核对两台机器的导出包。校验通过后生成独立汇总，绝不改写任一原始数据库。"""

import argparse
import csv
import json
import re
from hashlib import sha256
from io import StringIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from app.core.export import csv_bytes

FILES = {"config.json", "events.jsonl", "faults.jsonl", "ledger.jsonl", "worlds.csv", "blind.csv"}


def verify(path: Path):
    with ZipFile(path) as source:
        if (
            set(source.namelist()) != FILES | {"manifest.json"}
            or len(source.infolist()) != len(FILES) + 1
        ):
            raise ValueError(f"{path.name} 的文件清单不完整或有重复")
        if sum(i.file_size for i in source.infolist()) > 64 * 1024**2:
            raise ValueError("归档超过 M0 容量上限")
        manifest = json.loads(source.read("manifest.json"))
        rid = manifest["run"]
        if manifest["schema"] != 1 or not re.fullmatch("[0-9a-f]{32}", rid):
            raise ValueError("归档版本或运行编号无效")
        if manifest["sha256"] != {name: sha256(source.read(name)).hexdigest() for name in FILES}:
            raise ValueError(f"{rid} 文件校验失败")
        rows = list(csv.DictReader(StringIO(source.read("worlds.csv").decode("utf-8-sig"))))
        if (
            len(rows) != 1
            or rows[0]["run"] != rid
            or json.loads(source.read("config.json"))["run"] != rid
        ):
            raise ValueError(f"{rid} 运行编号不一致")
        # 本版汇总没有任何允许公式的列，避免表格软件将外部文本当作公式。
        if any(
            not v or v.lstrip().startswith(("=", "+", "-", "@")) for v in rows[0] if v is not None
        ) or any(
            not isinstance(value, str) or value.lstrip().startswith(("=", "+", "-", "@"))
            for value in rows[0].values()
        ):
            raise ValueError("汇总包含不安全的字段")
        return rid, manifest["sha256"], rows[0]


def merge(paths: list[Path], output: Path):
    runs = {}
    conflicts = set()
    for path in paths:
        rid, hashes, row = verify(path)
        if rid in runs and runs[rid][0] != hashes:
            conflicts.add(rid)
        runs[rid] = (hashes, row)
    if conflicts:
        raise ValueError("同编号不同内容，停止合并 " + ", ".join(sorted(conflicts)))
    if not runs:
        raise ValueError("至少需要一份归档")
    content = csv_bytes([value[1] for value in runs.values()])
    with output.open("xb") as destination:
        destination.write(content)
    return len(runs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path, nargs="+")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(f"已合并 {merge(args.archives, args.output)} 个独立世界")
    except (OSError, BadZipFile, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
