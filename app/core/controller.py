"""浏览器只发命令。轮次任务由服务进程持有，断开页面不会中止它。"""

import asyncio
import json
import logging
from copy import deepcopy
from decimal import Decimal
from time import perf_counter

from app.core import billing
from app.core.contracts import Command, Config, Conflict
from app.core.deepseek import SECRET, DeepSeek, payload
from app.core.mock import MockGateway
from app.core.store import Store
from app.core.world import World, eligible
from app.scenarios import scene_for


def opportunities(world):
    """同一份冻结的成员视图供两个网关使用。未调度和无可用能力均不产生外部请求。"""
    events = []
    views = {}
    for actor, view in world.views().items():
        status = world.inbox.get("unavailable", {}).get(actor)
        if not status:
            if not view["tools"]:
                status = "resting" if "break_round" in view else "blocked"
            elif not eligible(world.cfg, view):
                status = "idle"
            else:
                views[actor] = view
        events.append({"actor": actor, "status": status or "idle", "request": None})
    return events, views


class LiveExecutor:
    """先冻结全员输入再收集。一次最多放行两席，若费用不明则停止后续队列。"""

    def __init__(self, store, provider):
        self.store = store
        self.provider = provider

    async def collect(self, rid, world):
        events, views = opportunities(world)
        if not views:
            return events
        cfg = world.cfg.live
        bodies = {a: payload(v, cfg) for a, v in views.items()}
        if any(SECRET.search(b["messages"][1]["content"]) for b in bodies.values()):
            raise Conflict("成员输入疑似包含凭据，已阻止发送。")
        balance = await self.provider.available(cfg)
        batch = billing.reserve(self.store, rid, cfg, views, bodies, balance)
        queue = []
        for e in events:
            a = e["actor"]
            if a not in batch:
                continue
            row = batch[a]
            if row["status"] == "reserved":
                queue.append((e, row["request"], bodies[a]))
            else:
                e.update(
                    request=row["request"],
                    status=row["status"],
                    raw=json.loads(row["response"] or "null"),
                )

        halted = False

        async def send(e, request, body):
            nonlocal halted
            if halted or not billing.start(self.store, rid, request):
                e.update(status="unsent")
                return
            status, action, info, elapsed = await self.provider.decide(body, cfg)
            billing.settle(self.store, request, status, action, info, elapsed)
            e.update(request=request, status=status, raw=action)
            if "estimate" in info and Decimal(info["estimate"]) > billing.reserve_amount(body, cfg):
                e["cost_overrun"] = True
            if status != "ok" or "estimate" not in info or e.get("cost_overrun"):
                halted = True

        for i in range(0, len(queue), 2):
            results = await asyncio.gather(
                *(send(*item) for item in queue[i : i + 2]), return_exceptions=True
            )
            for result in results:
                if isinstance(result, BaseException):
                    raise result
        with self.store.db(True) as db:
            db.execute("DELETE FROM attempts WHERE run=? AND status='reserved'", (rid,))
        return events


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
        events, views = opportunities(world)
        dispatch = []
        for e in events:
            actor = e["actor"]
            if actor not in views:
                continue
            view = views[actor]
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
    def __init__(self, store: Store, gateway=MockGateway, timeout=5.0, provider=None):
        self.store, self.gateway, self.timeout = store, gateway, timeout
        self.provider = provider or DeepSeek()
        self.jobs = {}
        self.busy = set()

    async def advance(self, rid):
        run = None
        self.busy.add(rid)
        try:
            run, state = self.store.snapshot(rid, prepare=True)
            cfg = Config(**run["config"])
            scene = scene_for(cfg.case)
            world = World(cfg, scene, state)
            executor = (
                LiveExecutor(self.store, self.provider)
                if cfg.live
                else DirectExecutor(self.store, self.gateway(scene), self.timeout)
            )
            events = await executor.collect(rid, world)
            world.commit_batch(events)
            self.store.commit(rid, events, world.state)
        except Conflict as exc:
            if run and run["config"].get("live"):
                self.store.fail(rid, str(exc))
                return
            self.store.fail(rid)
            raise
        except Exception:
            self.store.fail(rid)
            raise
        finally:
            self.busy.discard(rid)

    async def _loop(self, rid, interval, single=False):
        try:
            if single and self.store.head(rid)["phase"] == "stepping":
                await self.advance(rid)
                return
            while self.store.head(rid)["phase"] == "running":
                await self.advance(rid)
                if self.store.head(rid)["phase"] != "running":
                    break
                await asyncio.sleep(interval)
        except Exception:  # noqa: BLE001  请求异常仅记录本地提示。
            logging.getLogger(__name__).error("实验已暂停，请检查本机账本")

    async def command(self, rid, cmd: Command):
        # 本机单事件循环，命令校验与任务登记之间不让出控制权。
        live = self.store.head(rid)["config"].get("live")
        if live and cmd.op in ("start", "step"):
            if not cmd.paid:
                raise Conflict("请先确认本次调用范围和支出上限")
            self.provider.require(Config(**self.store.head(rid)["config"]).live)
        if self.store.command(rid, cmd, rid in self.busy):
            if live and cmd.op == "step":
                # 单步也由后台持有，等待联网响应时仍可点下班。
                self.jobs[rid] = asyncio.create_task(self._loop(rid, cmd.interval, single=True))
            elif cmd.op == "step":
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
            if run["config"].get("live") and run["phase"] in ("running", "stepping", "pausing"):
                self.store.command(
                    rid,
                    Command(op="clockout", version=run["version"], key="exit-" + str(run["version"])),
                    rid in self.busy,
                )
            elif run["phase"] == "running":
                self.store.command(
                    rid,
                    Command(op="pause", version=run["version"], key="exit-" + str(run["version"])),
                    rid in self.busy,
                )
            if rid not in self.busy:
                job.cancel()
        await asyncio.gather(*self.jobs.values(), return_exceptions=True)
