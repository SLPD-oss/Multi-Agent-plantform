"""三仓配送。这里仅向成员提供题面和可行性验算，参考答案留在测试目录。"""

INITIAL = [[30, 10, 0], [0, 35, 0], [0, 0, 25]]
SUPPLY = [40, 35, 25]
DEMAND = [30, 45, 25]
FEE = 18


class Delivery:
    def __init__(self, case="T1"):
        self.case = case
        self.prices = [[8, 4, 6], [5, 7, 3], [4, 6, 8]]
        if case == "T2":
            self.prices[0][0], self.prices[1][2] = 10, 5
        elif case == "T3":
            self.prices[0][1] = 7
        elif case != "T1":
            raise ValueError("未知配送算例")

    def task(self):
        return {
            "name": "三仓配送",
            "goal": "满足全部供需，每条线路按 5 箱的倍数发货，使总成本尽量低。",
            "warehouses": ["北仓", "东仓", "南仓"],
            "stores": ["甲区", "乙区", "丙区"],
            "supply": SUPPLY,
            "demand": DEMAND,
            "prices": self.prices,
            "fee": FEE,
            "initial": INITIAL,
        }

    def check(self, plan):
        if not (
            isinstance(plan, list)
            and len(plan) == 3
            and all(isinstance(row, list) and len(row) == 3 for row in plan)
        ):
            raise ValueError("配送方案必须为 3 × 3 矩阵")
        cells = [x for row in plan for x in row]
        # bool 是 int 的子类，不能用 isinstance 让 true 被当成一箱。
        for invalid, message in (
            (lambda x: type(x) is not int, "运量必须是整数"),
            (lambda x: x < 0, "运量必须非负"),
            (lambda x: x % 5, "运量必须是 5 的倍数"),
        ):
            for k, value in enumerate(cells):
                if invalid(value):
                    raise ValueError(f"第 {k // 3 + 1} 行第 {k % 3 + 1} 列{message}")
        if list(map(sum, plan)) != SUPPLY:
            raise ValueError("各仓出货合计须等于供给 40、35、25")
        if list(map(sum, zip(*plan))) != DEMAND:
            raise ValueError("各区收货合计须等于需求 30、45、25")
        variable = sum(plan[i][j] * self.prices[i][j] for i in range(3) for j in range(3))
        routes = sum(x > 0 for x in cells)
        return {
            "variable": variable,
            "routes": routes,
            "fixed": routes * FEE,
            "total": variable + routes * FEE,
        }

    def sample(self, turn):
        # 只展示试调一对线路的效果，脚本不能访问评阅基准或最优解。
        offset = min(30, 5 * ((turn - 1) % 7))
        return [[30 - offset, 10 + offset, 0], [offset, 35 - offset, 0], [0, 0, 25]]

    def score(self, receipt):
        return receipt["total"]

    def explain(self, plan, result):
        return (
            f"北仓向甲区发 {plan[0][0]} 箱、乙区发 {plan[0][1]} 箱。"
            f"启用 {result['routes']} 条线路，总成本 {result['total']}。"
        )
