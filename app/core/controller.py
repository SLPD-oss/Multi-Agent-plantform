"""浏览器只发命令。轮次任务由服务进程持有，断开页面不会中止它。"""

import asyncio
import json
import logging
from copy import deepcopy
from time import perf_counter

from app.core.contracts import Command, Config
from app.core.mock import MockGateway
from app.core.store import Store
from app.core.world import World, eligible
from app.scenarios import scene_for


class DirectExecutor:
    """一份授权输入最多派发一次。等齐这一批，按成员编号封存，绝不按返回时间排序。"""

    def __init__(self, store, gateway, timeout):
        self.store, self.gateway, self.timeout = store, gateway, timeout

    async def _send(self, rid, request, view):
        # gather 创建协程至实际派发之间可能收到下班指令。只可撤回尚未进入网关的预留。
        if self.store.withdraw_if_off(rid, request):
            return {"request": None, "status": "off_duty"}
        start = perf_counter()
        response = None
        # 取消与截止判定共用事件循环时钟。独立计时器只统计耗时，避免跨系统时钟精度不同。
        loop = asyncio.get_running_loop()
        deadline = loop.time() + self.timeout
        try:
            async with asyncio.timeout_at(deadline) as timer:
                response = await self.gateway.decide(deepcopy(view))
            # 有些执行器捕获取消后仍返回。保留迟到诊断和用量，禁止动作进入世界。
            status = "late" if timer.expired() or loop.time() >= deadline else "ok"
        except TimeoutError:
            status = "timeout"
        self.store.settle(request, status, response, round((perf_counter() - start) * 1000))
        return {"status": status, "raw": response}

    async def collect(self, rid, world):
        views = world.views()
        events = []
        dispatch = []
        for actor, view in views.items():
            e = {"actor": actor, "status": "idle", "request": None}
            events.append(e)
            if actor in world.inbox.get("unavailable", {}):
                e["status"] = world.inbox["unavailable"][actor]
                continue
            if not view["tools"]:
                e["status"] = "resting" if "break_round" in view else "blocked"
                continue
            if not eligible(world.cfg, view):
                continue
            row = self.store.reserve(rid, view["round"], actor, view)
            if not row:
                e.update(status="budget", error="模拟额度不足")
                continue
            e["request"] = row["request"]
            if row["status"] == "new":
                dispatch.append((e, view))
            else:
                e.update(status=row["status"], raw=json.loads(row["response"] or "null"))
        results = await asyncio.gather(
            *(self._send(rid, e["request"], v) for e, v in dispatch), return_exceptions=True
        )
        for (event, _), result in zip(dispatch, results):
            if isinstance(result, BaseException):
                raise result
            event.update(result)
        return events


class Controller:
    def __init__(self, store: Store, gateway=MockGateway, timeout=5.0):
        self.store, self.gateway, self.timeout = store, gateway, timeout
        self.jobs = {}
        self.busy = set()

    async def advance(self, rid):
        self.busy.add(rid)
        try:
            run, state = self.store.snapshot(rid, prepare=True)
            cfg = Config(**run["config"])
            scene = scene_for(cfg.case)
            world = World(cfg, scene, state)
            executor = DirectExecutor(self.store, self.gateway(scene), self.timeout)
            events = await executor.collect(rid, world)
            world.commit_batch(events)
            self.store.commit(rid, events, world.state)
        except Exception:
            self.store.fail(rid)
            raise
        finally:
            self.busy.discard(rid)

    async def _loop(self, rid, interval):
        try:
            while self.store.head(rid)["phase"] == "running":
                await self.advance(rid)
                if self.store.head(rid)["phase"] != "running":
                    break
                await asyncio.sleep(interval)
        except Exception:
            logging.getLogger(__name__).exception("实验已暂停，请检查本机账本")

    async def command(self, rid, cmd: Command):
        # 本机单事件循环，命令校验与任务登记之间不让出控制权。
        if self.store.command(rid, cmd, rid in self.busy):
            if cmd.op == "step":
                await self.advance(rid)
            elif cmd.op == "start":
                self.jobs[rid] = asyncio.create_task(self._loop(rid, cmd.interval))
            elif cmd.op in ("pause", "stop", "clockout") and rid not in self.busy:
                job = self.jobs.get(rid)
                if job and not job.done():
                    job.cancel()
        return self.store.head(rid)

    async def close(self):
        # 正常退出只暂停；若已有在途请求就等待本轮提交，不能把关机误报成事务故障。
        for rid, job in self.jobs.items():
            if job.done():
                continue
            run = self.store.head(rid)
            if run["phase"] == "running":
                self.store.command(
                    rid,
                    Command(op="pause", version=run["version"], key="exit-" + str(run["version"])),
                    rid in self.busy,
                )
            if rid not in self.busy:
                job.cancel()
        await asyncio.gather(*self.jobs.values(), return_exceptions=True)
