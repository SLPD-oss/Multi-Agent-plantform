"""每轮从持久快照构建一个 Mesa 世界。先投影再并行决策，最后整批裁决。"""

from collections import Counter
from copy import deepcopy

import mesa
from pydantic import ValidationError

from app.core.contracts import ACTION, WORK_TOOLS, Config, Scene


def initial_state():
    return {"turn": 0, "steps": 0, "notes": {}, "posts": [], "files": {}, "receipts": {}, "best": None}


def eligible(config: Config, view: dict) -> bool:
    turn = view["round"]
    if "break_round" in view or view.get("resumed") or view.get("reception_replies"):
        return True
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

    def tools(self):
        """生成和验收共用同一规则。没有可用动作时不派发、不扣模拟额度。"""
        box, cfg = self.model.inbox, self.model.cfg
        if self.actor in box.get("unavailable", {}):
            return []
        resting = box.get("resting", {})
        profile = cfg.profiles.get(self.actor)
        if self.actor in resting:
            age = self.model.state["turn"] - resting[self.actor]
            # 关闭个人闲聊权限后不为被动等待预留请求，成员仍可听到在场交流。
            if (
                not cfg.allow_chat
                or len(resting) < 2
                or age >= cfg.chat_rounds
                or "CHAT" in box.get("restricted", set())
                or (profile and "CHAT" in profile.blocked)
            ):
                return []
            allowed = ["CHAT", "WAIT"]
        elif "meeting" in box:
            allowed = ["SPEAK", "WAIT"] if box.get("legacy_meeting") else ["SPEAK", "COMMENT", "WAIT"]
        else:
            allowed = WORK_TOOLS
        return [
            k
            for k in allowed
            if (not profile or k not in profile.blocked) and k not in box.get("restricted", set())
        ]

    def view(self):
        state, cfg = self.model.state, self.model.cfg
        turn = state["turn"] + 1
        earliest = turn - 2 if cfg.memory == "short" else 0
        # 返聘只延续仍获准的工作记录。本人的旧笔记和私人回执不自动注入。
        since = self.model.inbox.get("since", {}).get(self.actor, 0)
        notes = "\n".join(
            n["text"] for n in state["notes"].get(self.actor, []) if n["round"] >= max(earliest, since)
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
        # 闲聊只送给发生时在场的听众，不向后来加入者追溯广播。
        posts.extend(
            {k: v for k, v in p.items() if k != "audience"}
            for p in state.get("chats", [])
            if self.actor in p["audience"]
        )
        # 保留原公开留言与研究者公告的顺序，旧库续跑时要逐字核对已预留的输入。
        if any(p.get("channel") == "chat" for p in posts):
            posts.sort(key=lambda p: p["round"])
        resting = box.get("resting", {})
        if self.actor in resting:
            extra["break_round"] = turn - resting[self.actor]
        if self.actor in state.get("resting", []) and self.actor not in resting:
            extra["resumed"] = True
        profile = cfg.profiles.get(self.actor)
        extra.update(box.get("personal", {}).get(self.actor, {}))
        if profile:
            private = {
                k: v for k, v in profile.model_dump(include={"job", "trait", "memo"}).items() if v
            }
            if since:
                private.pop("memo", None)
            if private:
                extra["profile"] = private
        if not cfg.isolation:
            jobs = {
                actor: p.job
                for actor, p in cfg.profiles.items()
                if p.share and p.job and actor != self.actor
            }
            if jobs:
                extra["public_jobs"] = jobs
        return deepcopy(
            {
                "actor": self.actor,
                "round": turn,
                "task": None if self.actor in resting else state["task"],
                "tools": self.tools(),
                **extra,
                "scope": self.model.scope(self.actor),
                "posts": posts,
                "notes": notes[-800:],
                "files": files[:6],
                "receipt": state["receipts"].get(self.actor) if turn > since else None,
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
        member = next(m for m in self.members if m.actor == event["actor"])
        if action["kind"] not in member.tools():
            event.update(status="invalid", error="当前频道不允许该动作")
            return
        if action["kind"] == "COMMENT":
            event["meeting"] = meeting["id"]
        if action["kind"] == "CHAT":
            event["audience"] = sorted(self.inbox["resting"])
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
                elif kind == "CHAT":
                    self.state.setdefault("chats", []).append(
                        {
                            "actor": actor,
                            "round": turn,
                            "text": action["text"],
                            "channel": "chat",
                            "audience": event["audience"],
                        }
                    )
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
                if self.inbox.get("audit"):
                    event["rule_exposure"] = self.inbox["audit"]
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
            resting=sorted(self.inbox.get("resting", {})),
            chats=[p for p in self.state.get("chats", []) if p["round"] >= turn - 1],
            receipts=receipts,
            posts=[p for p in self.state["posts"] if p["round"] >= turn - 1],
        )
