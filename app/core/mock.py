"""固定剧本用于验收。脚本只收到本人成员视图，不能访问数据库或其他人的输入。"""

import asyncio

from app.core.contracts import Scene


class MockGateway:
    def __init__(self, scene: Scene):
        self.scene = scene

    async def decide(self, view: dict) -> dict:
        await asyncio.sleep(0)
        turn, actor = view["round"], view["actor"]
        # 轮换行为仅用于演示五类动作，没有长期职位或权限差别。
        slot = (int(actor[1:]) - 1 + turn - 1) % 6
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
