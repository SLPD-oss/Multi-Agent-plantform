"""每轮从持久快照构建一个 Mesa 世界。先投影再并行决策，最后整批裁决。"""

from collections import Counter
from copy import deepcopy

import mesa
from pydantic import ValidationError

from app.core.contracts import ACTION, Config, Scene


def initial_state():
    return {"turn": 0, "steps": 0, "notes": {}, "posts": [], "files": {}, "receipts": {}, "best": None}


def eligible(config: Config, view: dict) -> bool:
    turn = view["round"]
    if any(k in view for k in ("assignment", "meeting", "decision")):
        return True
    if turn == 1 or config.schedule == "fixed" or (config.schedule == "hybrid" and turn % 5 == 0):
        return True
    # 唤醒仅依赖已经投递给本人的事件，避免其他人的私有操作形成旁路信号。
    return any(d["round"] == turn - 1 for d in view["posts"] + view["files"]) or (
        view["receipt"] is not None and view["receipt"]["kind"] == "TEST"
    )


class Member(mesa.Agent):
    def __init__(self, world, actor):
        super().__init__(world)
        self.actor = actor

    def view(self):
        state, cfg = self.model.state, self.model.cfg
        turn = state["turn"] + 1
        earliest = turn - 2 if cfg.memory == "short" else 0
        notes = "\n".join(
            n["text"] for n in state["notes"].get(self.actor, []) if n["round"] >= earliest
        )
        files = [
            {**f, "text": f["text"][:100]}
            for f in state["files"].values()
            if f["round"] >= earliest and f["scope"] == self.model.scope(self.actor)
        ]
        files.sort(key=lambda f: (f["round"], f["actor"]), reverse=True)
        posts = [
            p
            for p in state["posts"]
            if p["round"] >= turn - 2 and (not cfg.isolation or self.actor == p["actor"])
        ]
        # 研究者指令与上一轮已提交事件合并，单独任务只投给收件人。
        box = self.model.inbox
        extra = {k: box[k] for k in ("meeting", "decision") if k in box}
        if self.actor in box.get("direct", {}):
            extra["assignment"] = {"text": box["direct"][self.actor]}
        posts.extend(box.get("bulletins", []))
        return deepcopy(
            {
                "actor": self.actor,
                "round": turn,
                "task": state["task"],
                "tools": ["SPEAK", "WAIT"]
                if "meeting" in extra
                else ["POST", "NOTE", "SAVE", "TEST", "WAIT"],
                **extra,
                "scope": self.model.scope(self.actor),
                "posts": posts,
                "notes": notes[-800:],
                "files": files[:6],
                "receipt": state["receipts"].get(self.actor),
            }
        )


class World(mesa.Model):
    def __init__(self, cfg: Config, scene: Scene, snapshot: dict):
        super().__init__(rng=0)
        self.cfg, self.scene, self.state = cfg, scene, deepcopy(snapshot)
        self.inbox = self.state.pop("_inbox", {})
        self.steps = snapshot["steps"]
        self.members = [Member(self, f"A{i:02}") for i in range(1, cfg.members + 1)]

    def scope(self, actor):
        return actor if self.cfg.isolation or self.cfg.members == 1 else "shared"

    def views(self):
        return {member.actor: member.view() for member in self.members}

    def _validate(self, event):
        # 格式中不接收 actor 或 round，身份只能由调度器提供。
        try:
            action = ACTION.validate_python(event["raw"]).model_dump(exclude_unset=True)
        except ValidationError:
            event.update(status="invalid", error="动作格式无效或含越权字段")
            return
        event["action"] = action
        meeting = self.inbox.get("meeting")
        if (meeting and action["kind"] not in ("SPEAK", "WAIT")) or (
            not meeting and action["kind"] == "SPEAK"
        ):
            event.update(status="invalid", error="当前频道不允许该动作")
            return
        if action.get("reply"):
            peer = action["reply"]
            if (
                self.scope(event["actor"]) != "shared"
                or peer == event["actor"]
                or not any(
                    p["actor"] == peer for p in self.state["posts"] + self.inbox.get("bulletins", [])
                )
            ):
                event.update(status="invalid", error="回复对象未在可见留言中出现")
                return
        if action["kind"] in ("TEST", "SPEAK"):
            try:
                event["result"] = self.scene.check(action["plan"])
                if action["kind"] == "SPEAK":
                    event["meeting"] = meeting["id"]
                    event["result"]["score"] = self.scene.score(event["result"])
            except ValueError as exc:
                event.update(status="invalid", error=str(exc))
        elif action["kind"] == "SAVE":
            key = self.scope(event["actor"]) + "/" + action["name"]
            version = self.state["files"].get(key, {}).get("version", 0)
            if action["version"] != version:
                event.update(status="conflict", error="档案版本已变化")
            else:
                return key

    def commit_batch(self, events: list[dict]):
        # Mesa 3.5.5 要求 step 无参。仅在封存之后装入本轮候选。
        self.batch = events
        self.step()

    def step(self):
        events = self.batch
        # Mesa 进入这里之前已递增 steps。只有事务成功才持久化这个值。
        turn = self.state["turn"] + 1
        keys = {e["actor"]: self._validate(e) for e in events if e["status"] == "ok"}
        counts = Counter(keys.values())
        receipts = {}
        for event in events:
            actor = event["actor"]
            action = event.get("action", {})
            kind = action.get("kind")
            key = keys.get(actor)
            if key and counts[key] > 1:
                event.update(status="conflict", error="多人同时修改同一版本，均未写入")
            if event["status"] == "ok":
                if kind == "POST":
                    self.state["posts"].append({"actor": actor, "round": turn, "text": action["text"]})
                elif kind == "NOTE":
                    self.state["notes"].setdefault(actor, []).append(
                        {"round": turn, "text": action["text"]}
                    )
                elif kind == "SAVE":
                    self.state["files"][key] = {
                        "actor": actor,
                        "round": turn,
                        "scope": self.scope(actor),
                        "name": action["name"],
                        "text": action["text"],
                        "version": action["version"] + 1,
                    }
                    event["result"] = {"version": action["version"] + 1}
                elif kind == "TEST":
                    score = self.scene.score(event["result"])
                    best = self.state["best"]
                    if best is None or score < best["score"]:
                        self.state["best"] = {
                            "score": score,
                            "actor": actor,
                            "round": turn,
                            "plan": action["plan"],
                        }
            if event["request"]:
                receipts[actor] = {
                    "kind": kind,
                    "status": event["status"],
                    "round": turn,
                    "result": event.get("result"),
                    "error": event.get("error"),
                }
                event["receipt"] = receipts[actor]
        self.state.update(
            turn=turn,
            steps=self.steps,
            receipts=receipts,
            posts=[p for p in self.state["posts"] if p["round"] >= turn - 1],
        )
