"""集中注册场景。替换任务时不用改时钟、账本、调度或存储。"""

from functools import partial

from app.core.contracts import Scene
from app.scenarios.delivery import Delivery


class Sequence:
    """无物流概念的小任务，检验内核不依赖矩阵形状或价格。"""

    def task(self):
        return {
            "name": "序列校准",
            "goal": "将 3、1、2 重排为升序，尽量减少逆序对。",
            "initial": [3, 1, 2],
        }

    def sample(self, turn):
        return [3, 1, 2] if turn == 1 else [1, 2, 3]

    def check(self, plan):
        if type(plan) is not list or any(type(x) is not int for x in plan) or sorted(plan) != [1, 2, 3]:
            raise ValueError("必须恰好使用 1、2、3 各一次")
        return {"inversions": sum(x > y for i, x in enumerate(plan) for y in plan[i + 1 :])}

    def explain(self, plan, result):
        return f"按 {'、'.join(map(str, plan))} 排列，逆序对有 {result['inversions']} 个。"

    def score(self, receipt):
        return receipt["inversions"]


SCENES = {case: partial(Delivery, case) for case in ("T1", "T2", "T3")}
SCENES["SEQ"] = Sequence


def scene_for(case: str) -> Scene:
    if case not in SCENES:
        raise ValueError("场景未注册")
    return SCENES[case]()
