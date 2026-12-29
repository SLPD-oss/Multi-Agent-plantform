"""只读导出。评阅表与研究者汇总分离，秘密、自由文本及私人记忆不出本机。"""

import csv
from hashlib import sha256
from io import BytesIO, StringIO
from uuid import NAMESPACE_URL, uuid5
from zipfile import ZIP_DEFLATED, ZipFile

from app import __version__
from app.core import billing, office
from app.core.collaboration import directions
from app.core.store import Store, encode


def csv_bytes(rows):
    out = StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    # BOM 方便 Windows 表格软件按 UTF-8 打开中文。
    return out.getvalue().encode("utf-8-sig")


def scrub(value):
    # 仅输出结构化事实。正文即便没有典型密钥前缀也可能是隐私。
    if isinstance(value, dict):
        return {
            k: scrub(v)
            if k
            not in {
                "text",
                "notes",
                "error",
                "name",
                "job",
                "trait",
                "memo",
                "public_jobs",
                "identities",
                "handoffs",
                "reception",
            }
            else "[已隐藏]"
            for k, v in value.items()
            if k != "raw"
        }
    if isinstance(value, list):
        return [scrub(x) for x in value]
    return value


def archive(store: Store, rid: str) -> bytes:
    buffer = BytesIO()
    with store.db() as db, ZipFile(buffer, "w", ZIP_DEFLATED) as out:
        run = store._run(db, rid)
        cfg = run["config"]
        state = store.frame(db, rid, run["turn"])
        initial = state["initial_score"]
        best = state["best"]
        orders = directions(db, rid, run["turn"])
        log = office.redacted(office.entries(db, rid, run["turn"]))
        changes = [e for e in log if e["op"] not in office.CONTROLS]
        selected = next((o for o in reversed(orders) if o["op"] == "decide"), None)
        sample = uuid5(NAMESPACE_URL, rid).hex[:16]
        conditions = {
            "source": "deepseek" if cfg.get("live") else "mock",
            "intervention": bool(orders or changes or cfg.get("profiles")),
            "case": cfg["case"],
            "members": cfg["members"],
            "isolation": cfg["isolation"],
            "memory": cfg["memory"],
            "schedule": cfg["schedule"],
        }
        # 不包含自由输入的实验名称。哈希按解压后文件计算，避免 ZIP 时间戳干扰重复识别。
        config = {k: v for k, v in cfg.items() if k != "title"}
        out.writestr(
            "config.json",
            encode(
                {
                    "core": state.get("created_with", "0.1.0"),
                    "exported_with": __version__,
                    "run": rid,
                    "config": scrub(config),
                    "task": state["task"],
                    "directions": scrub(orders),
                    "office": log,
                }
            ),
        )
        faults = [
            dict(row)
            for row in db.execute("SELECT turn,code FROM faults WHERE run=? ORDER BY rowid", (rid,))
        ]
        out.writestr("faults.jsonl", "".join(encode(r) + "\n" for r in faults))
        with out.open("events.jsonl", "w") as stream:
            for e in store.records(db, rid):
                # 未通过判定的任意载荷不进入导出，以免夹带个人信息。
                if e["status"] != "ok":
                    e["action"] = {"kind": e.get("action", {}).get("kind")}
                # 轮后指令从下一轮起生效，不能把早先记录标为已干预。
                tags = {
                    **conditions,
                    "intervention": bool(
                        cfg.get("profiles")
                        or (orders and e["round"] > orders[0]["round"])
                        or (changes and e["round"] > changes[0]["round"])
                    ),
                }
                stream.write((encode(dict(**scrub(e), **tags)) + "\n").encode())
        ledger = [
            dict(row)
            for row in db.execute(
                """SELECT request,turn,actor,status,units,elapsed_ms
            FROM attempts WHERE run=? ORDER BY turn,actor""",
                (rid,),
            )
        ]
        if cfg.get("live"):
            # 正式账户流水号仅供本机对账，导出用平台生成的请求号串联。
            bills = {r["request"]: r for r in billing.rows(db, rid)}
            for row in ledger:
                bill = bills[row["request"]]
                bill.pop("provider_id")
                row.update(bill, provider="deepseek", currency=cfg["live"]["currency"])
        out.writestr("ledger.jsonl", "".join(encode(r) + "\n" for r in ledger))
        out.writestr(
            "worlds.csv",
            csv_bytes(
                [
                    dict(
                        run=rid,
                        sample=sample,
                        **conditions,
                        rounds=run["turn"],
                        phase=run["phase"],
                        steps=state["steps"],
                        graph_steps=0,
                        budget=cfg["budget"],
                        requests=len(ledger),
                        spent=sum(r["units"] or 0 for r in ledger),
                        pending=sum(r["units"] is None for r in ledger),
                        initial=initial,
                        has_feasible=bool(best),
                        member_best=best["score"] if best else None,
                        best_actor=best["actor"] if best else None,
                        best_round=best["round"] if best else None,
                        adopted=selected["choice"]["score"] if selected else None,
                    )
                ]
            ),
        )
        # 单独交付本表给盲评员。实验条件和还原映射只在研究者汇总中保留。
        out.writestr(
            "blind.csv",
            csv_bytes(
                [
                    {
                        "sample": sample,
                        "proposal": encode(best["plan"]) if best else None,
                        "assessment": None,
                        "comment": None,
                    }
                ]
            ),
        )
    with ZipFile(buffer, "r") as source:
        files = {name: sha256(source.read(name)).hexdigest() for name in source.namelist()}
    with ZipFile(buffer, "a", ZIP_DEFLATED) as out:
        out.writestr("manifest.json", encode({"schema": 1, "run": rid, "sha256": files}))
    return buffer.getvalue()
