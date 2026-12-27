"""协议冻结后，世界、成员与调度器共用同一份只读配置。"""

from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter


class Scene(Protocol):
    """场景只给出公开题面、示例候选、校验和评分。费用或损失均以小为优。"""

    def task(self) -> dict: ...
    def sample(self, turn: int) -> Any: ...
    def check(self, plan: Any) -> dict: ...
    def score(self, receipt: dict) -> int: ...


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True, str_strip_whitespace=True)


class Config(Strict):
    title: str = Field(default="六人配送实验", min_length=1, max_length=32)
    case: str = Field(default="T1", min_length=1, max_length=24)
    members: int = Field(default=6, ge=1, le=6)
    limit: int = Field(default=20, ge=1, le=100)
    budget: int = Field(default=120, ge=1, le=600)
    isolation: bool = False
    memory: Literal["short", "long"] = "long"
    schedule: Literal["fixed", "event", "hybrid"] = "fixed"


class Command(Strict):
    op: Literal["step", "start", "pause", "stop", "resolve"]
    version: int = Field(ge=0)
    key: str = Field(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    interval: float = Field(default=1.5, ge=0.2, le=30)


class Message(Strict):
    kind: Literal["POST", "NOTE"]
    text: str = Field(min_length=1, max_length=800)


class Save(Strict):
    kind: Literal["SAVE"]
    name: str = Field(min_length=1, max_length=40)
    version: int = Field(ge=0)
    text: str = Field(min_length=1, max_length=2000)


class TestPlan(Strict):
    kind: Literal["TEST"]
    plan: Any


class Wait(Strict):
    kind: Literal["WAIT"]


ACTION = TypeAdapter(Message | Save | TestPlan | Wait)


class Conflict(Exception):
    """命令或提交不再适用于当前世界，客户端应刷新。"""
