"""仅供本机研究者使用的控制接口，成员脚本无权访问。"""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse, Response

from app import __version__
from app.appearance import register_appearance
from app.core import collaboration, office
from app.core.contracts import Command, Config, Conflict, Direction, Strict
from app.core.controller import Controller
from app.core.export import archive
from app.core.store import Store
from app.scenarios import scene_for


class Trial(Strict):
    plan: Any


def create_api(path: Path, demo=False):
    store = Store(path)
    controller = Controller(store)

    @asynccontextmanager
    async def lifespan(_app):
        # 仅首次初始化空库时准备独立样例，刷新页面和读取历史不会创建请求。
        if demo and not store.runs():
            rid = store.create(Config(title="六人配送 · 示例"))
            for i in range(3):
                await controller.command(
                    rid, Command(op="step", version=store.head(rid)["version"], key=f"demo-{i}")
                )
        yield
        await controller.close()

    api = FastAPI(
        title="多智能体实验室", version=__version__, lifespan=lifespan, docs_url=None, redoc_url=None
    )
    api.state.controller = controller
    register_appearance(api, path.with_suffix(".appearance.json"))

    @api.middleware("http")
    async def local_write(request: Request, call_next):
        # 防止其他网页借用户的本机浏览器向控制台发起跨源写入。
        if request.method == "POST" and request.url.path.startswith("/api/"):
            origin = request.headers.get("origin")
            if origin and origin != str(request.base_url).rstrip("/"):
                return JSONResponse({"detail": "只允许同源操作"}, status_code=403)
        return await call_next(request)

    @api.exception_handler(KeyError)
    async def missing(request, exc):
        return JSONResponse({"detail": exc.args[0]}, status_code=404)

    @api.exception_handler(ValueError)
    async def bad_value(request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=422)

    @api.exception_handler(Conflict)
    async def conflict(request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=409)

    @api.get("/api/runs")
    async def runs():
        return store.runs()

    @api.post("/api/runs", status_code=201)
    async def create(cfg: Config):
        return store.head(store.create(cfg))

    @api.get("/api/runs/{rid}")
    async def read(rid: str, turn: int | None = Query(None, ge=0)):
        return store.read(rid, turn)

    @api.get("/api/runs/{rid}/events")
    async def events(
        rid: str,
        after: int = Query(0, ge=0),
        actor: str | None = Query(None, pattern="^A[0-9]{2}$"),
        limit: int = Query(100, ge=1, le=600),
    ):
        # 此接口面向本机研究者，含私人输入。脚本执行器只接收自己的授权副本。
        with store.db() as db:
            return list(store.records(db, rid, after=after, actor=actor, limit=limit))

    @api.get("/api/runs/{rid}/head")
    async def head(rid: str):
        return store.head(rid)

    @api.post("/api/runs/{rid}/commands")
    async def command(rid: str, cmd: Command):
        return await controller.command(rid, cmd)

    @api.post("/api/runs/{rid}/directions")
    async def issue(rid: str, cmd: Direction):
        return store.issue(rid, cmd)

    @api.post("/api/runs/{rid}/office")
    async def change(rid: str, cmd: office.Change):
        return store.issue(rid, cmd)

    @api.get("/api/runs/{rid}/journal")
    async def journal(rid: str, turn: int | None = Query(None, ge=0)):
        # 仅本机研究者读取完整记录。绑定轮次避免历史查询提前看到后续事件。
        with store.db() as db:
            run = store._run(db, rid)
            end = run["turn"] if turn is None else turn
            office.require(end <= run["turn"], "此轮尚未提交")
            return {
                "actions": [e for e in store.records(db, rid) if e["round"] <= end],
                "orders": collaboration.directions(db, rid, end),
                "log": office.entries(db, rid, end),
            }

    @api.post("/api/runs/{rid}/check")
    async def check(rid: str, trial: Trial):
        # 手工试算不写入世界，也不计为成员提交或团队选择。
        scene = scene_for(store.head(rid)["config"]["case"])
        return scene.check(trial.plan)

    @api.get("/api/runs/{rid}/export")
    def export(rid: str):
        return Response(
            archive(store, rid),
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="agent-lab-{rid[:8]}.zip"'},
        )

    return api
