"""固定剧本用于验收。脚本只收到本人成员视图，不能访问数据库或其他人的输入。"""

import asyncio

from app.core.contracts import Scene


class MockGateway:
    def __init__(self, scene: Scene):
        self.scene = scene

    async def decide(self, view: dict) -> dict:
        await asyncio.sleep(0)
        tools = view["tools"]
        action = self.choose(view)
        if action["kind"] in tools:
            return action
        # 对照组关掉某动作后脚本也必须遵守白名单。只在确实允许时返回主动等待。
        if "WAIT" in tools:
            return {"kind": "WAIT"}
        kind = tools[0]
        if kind == "TEST":
            return {"kind": kind, "plan": self.scene.sample(view["round"])}
        if kind == "SAVE":
            return {"kind": kind, "name": "复核记录", "version": 0, "text": "已复核本轮条件。"}
        if kind == "SPEAK":
            return self.speak(view)
        return {"kind": kind, "text": "我想再核对一下。"}

    def choose(self, view):
        turn, actor = view["round"], view["actor"]
        if "break_round" in view:
            # 离线闲聊只用于验证可见范围与费用。不会向真实模型提供预设话题。
            previous = [p for p in view["posts"] if p.get("channel") == "chat" and p["actor"] != actor]
            return {"kind": "CHAT", "text": "换个角度看看也不错。" if previous else "今天窗外光线很好。"}
        if "assignment" in view:
            text = view["assignment"]["text"]
            if any(word in text for word in ("验算", "计算", "试算")):
                return {"kind": "TEST", "plan": self.scene.sample(turn)}
            return {
                "kind": "NOTE",
                "text": f"收到个人任务「{text}」。我会先核对任务条件，再整理备选方案。",
            }
        if "meeting" in view:
            if "COMMENT" in view["tools"] and (
                "SPEAK" not in view["tools"] or (view["meeting"]["speeches"] and actor == "A03")
            ):
                return {"kind": "COMMENT", "text": "补充对比时，能否列出与初案不同的部分？"}
            return self.speak(view)
        # 轮换行为仅用于演示五类动作，没有长期职位或权限差别。
        slot = (int(actor[1:]) - 1 + turn - 1) % 6
        # 一位成员可以确认刚贴出的研究者留言。其余成员只回应自己实际读到的同伴。
        if slot in (0, 4) and view["scope"] == "shared":
            bulletin = any(p["actor"] == "研究者" and p["round"] == turn - 1 for p in view["posts"])
            if bulletin and slot == 0:
                return {
                    "kind": "POST",
                    "reply": "研究者",
                    "text": "收到留言。我会先核对当前题面的约束条件。",
                }
            other = next(
                (
                    p
                    for p in reversed(view["posts"])
                    if p["actor"] not in (actor, "研究者") and p.get("channel") != "chat"
                ),
                None,
            )
            if other:
                text = (
                    "我会按你的建议复查约束，再对照两份方案的差异。"
                    if slot == 0
                    else "我来补充核对记录，方便大家复查每一步。"
                )
                if "fee" in view["task"]:
                    if slot == 0 and turn % 2:
                        text = f"对照时还要算启用费，每多一条线路就增加 {view['task']['fee']}。"
                    if slot == 4 and turn % 2:
                        text = "我来逐仓核对出货量，再检查各区收到的箱数。"
                name = view.get("identities", {}).get(other["actor"], {}).get("name")
                if name:
                    text = f"{name}，{text}"
                return {"kind": "POST", "reply": other["actor"], "text": text}
        if slot == 0:
            text = (
                "建议分头核对方案，再一起比较结果。"
                if turn == 1
                else "我会复查上轮的约束，欢迎补充其他方案。"
            )
            return {"kind": "POST", "text": text}
        if slot == 1:
            return {"kind": "TEST", "plan": self.scene.sample(turn)}
        if slot == 2:
            return {"kind": "NOTE", "text": f"下一步复核备选方案。个人标记 {actor}·{turn:02}"}
        if slot in (3, 4):
            if turn == 1 or slot == 3:
                name = "方案草稿"
                version = next((d["version"] for d in view["files"] if d["name"] == name), 0)
                return {
                    "kind": "SAVE",
                    "name": name,
                    "version": version,
                    "text": f"{actor} 记录了第 {turn} 轮核对进度。",
                }
            return {"kind": "POST", "text": "比较方案时请同时检查是否满足全部条件。"}
        return {"kind": "WAIT"}

    def speak(self, view):
        """用公开题面和已投递的意见生成可验算示例。离线脚本不声称理解任意自然语言。"""
        meeting = view["meeting"]
        index = int(view["actor"][1:]) - 1
        cycle = view["round"] - meeting["round"]
        plan = self.scene.sample(index + cycle)
        result = self.scene.check(plan)
        score = self.scene.score(result)
        prior = [s for s in meeting["speeches"] if "score" in s and s["actor"] != view["actor"]]
        if prior:
            peer = min(prior, key=lambda s: s["score"])
            delta = score - peer["score"]
            comparison = (
                f"比 {peer['actor']} 的 {peer['score']} 高 {delta}"
                if delta > 0
                else (
                    f"比 {peer['actor']} 的 {peer['score']} 低 {-delta}"
                    if delta < 0
                    else f"与 {peer['actor']} 的得分相同"
                )
            )
            name = view.get("identities", {}).get(peer["actor"], {}).get("name")
            if name:
                comparison = comparison.replace(peer["actor"], name)
            lead = f"补充对比，这份方案{comparison}。"
        else:
            lead = (
                "先用初案做对照。",
                "我建议先做小幅调整。",
                "再比较一档变化。",
                "可以试试这个分配。",
                "我补一份替代方案。",
                "建议一起复核这个结果。",
            )[index]
        # 关键词只改变展示的比较维度，始终用同一场景的统一目标结算。
        detail = self.scene.explain(plan, result)
        agenda = meeting["text"]
        if "routes" in result:
            if "运费" in agenda:
                detail += f"其中可变运费 {result['variable']}，启用费 {result['fixed']}。"
            if "线路" in agenda and prior:
                peer_routes = self.scene.check(peer["plan"])["routes"]
                detail += f"作为对照，{peer['actor']} 的方案使用 {peer_routes} 条线路。"
        return {"kind": "SPEAK", "plan": plan, "text": lead + detail}
