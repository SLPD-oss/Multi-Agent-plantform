"""验算题用例独立保存参考答案，决策执行器不能读取评阅数据。"""

from itertools import product

import pytest

from app.scenarios.delivery import INITIAL, Delivery


def feasible_plans():
    # 按 5 箱为一单位枚举左上四格，用供需守恒唯一确定其余五格。
    for a, b, c, d in product(range(7), range(9), range(7), range(8)):
        cells = [a, b, 8 - a - b, c, d, 7 - c - d, 6 - a - c, 9 - b - d, a + b + c + d - 10]
        if min(cells) >= 0:
            yield [[5 * x for x in cells[i : i + 3]] for i in (0, 3, 6)]


@pytest.mark.parametrize("case,initial,lowest", [("T1", 797, 485), ("T2", 857, 535), ("T3", 827, 605)])
def test_benchmark(case, initial, lowest):
    scene = Delivery(case)
    assert scene.check(INITIAL)["total"] == initial
    costs = [scene.check(plan)["total"] for plan in feasible_plans()]
    assert len(costs) == 412
    assert min(costs) == lowest
    if case == "T1":
        assert costs.count(485) == 2
        assert scene.check(INITIAL) == {"variable": 725, "fixed": 72, "routes": 4, "total": 797}


@pytest.mark.parametrize(
    "value,error", [(-5, "非负"), (5.0, "整数"), (True, "整数"), (21, "5 的"), (25, "供给")]
)
def test_bad_plan(value, error):
    with pytest.raises(ValueError, match=error):
        Delivery().check([[value, 10, 0], [0, 35, 0], [0, 0, 25]])


def test_shape_columns_and_variants():
    with pytest.raises(ValueError, match="3 × 3"):
        Delivery().check([[0, 0, 0]])
    with pytest.raises(ValueError, match="需求"):
        Delivery().check([[25, 15, 0], [0, 35, 0], [0, 0, 25]])
    assert Delivery().task()["prices"][0][0] == 8


def test_both_optimal_plans():
    for plan in ([[0, 40, 0], [5, 5, 25], [25, 0, 0]], [[0, 40, 0], [10, 0, 25], [20, 5, 0]]):
        assert Delivery().check(plan)["total"] == 485
