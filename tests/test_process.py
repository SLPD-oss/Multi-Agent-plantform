"""真正退出解释器后，另一进程只用本机数据库从第三轮恢复，验证没有隐含内存依赖。"""

import subprocess
import sys

from app.core.contracts import Config
from app.core.store import Store

RUN = """
import asyncio
import sys
from app.core.contracts import Command
from app.core.controller import Controller
from app.core.store import Store

async def play():
    db = Store(sys.argv[1])
    controller = Controller(db)
    rid = sys.argv[2]
    for _ in range(int(sys.argv[3])):
        version = db.head(rid)["version"]
        await controller.command(rid, Command(op="step", version=version, key=f"advance-{version}"))
    await controller.close()

asyncio.run(play())
"""


def test_fresh_process_recovery(tmp_path):
    store = Store(tmp_path / "restart.db")
    interrupted = store.create(Config())
    reference = store.create(Config())

    def advance(rid, times):
        subprocess.run(
            [sys.executable, "-c", RUN, str(store.path), rid, str(times)], check=True, timeout=60
        )

    advance(interrupted, 3)
    assert store.head(interrupted)["turn"] == 3
    advance(interrupted, 2)
    advance(reference, 5)
    assert store.snapshot(interrupted)[1] == store.snapshot(reference)[1]
    assert store.read(interrupted)["ledger"] == {"requests": 30, "spent": 30, "pending": 0}

    def facts(rid, turn):
        return [
            (e["actor"], e["status"], e["view"], e["raw"], e["receipt"])
            for e in store.read(rid, turn)["events"]
        ]

    for turn in range(1, 6):
        assert facts(interrupted, turn) == facts(reference, turn)
