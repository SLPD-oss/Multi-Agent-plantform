"""协议冻结后，世界、成员与调度器共用同一份只读配置。"""

from datetime import date
from decimal import Decimal
from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator


class Scene(Protocol):
    """场景只给出公开题面、示例候选、校验和评分。费用或损失均以小为优。"""

    def task(self) -> dict: ...
    def sample(self, turn: int) -> Any: ...
    def check(self, plan: Any) -> dict: ...
    def explain(self, plan: Any, result: dict) -> str: ...
    def score(self, receipt: dict) -> int: ...


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True, str_strip_whitespace=True)


WORK_TOOLS = ("POST", "NOTE", "SAVE", "TEST", "WAIT")
Tool = Literal["POST", "NOTE", "SAVE", "TEST", "WAIT", "COMMENT", "SPEAK", "CHAT"]


class Profile(Strict):
    """研究者的对照条件。职业是文本，不会隐式改变权限。"""

    job: str = Field(default="", max_length=24)
    trait: str = Field(default="", max_length=80)
    memo: str = Field(default="", max_length=240)
    share: bool = False
    blocked: list[Tool] = Field(default_factory=list, max_length=8)


class LiveConfig(Strict):
    """真实实验独立冻结模型、单次上限与人工核对的费率。金额用十进制字符串传输。"""

    model: str = Field(pattern=r"^deepseek-[a-zA-Z0-9._-]{1,80}$")
    currency: Literal["CNY", "USD"]
    cap: str = Field(pattern=r"^[0-9]{1,7}(\.[0-9]{1,8})?$")
    hit: str = Field(pattern=r"^[0-9]{1,7}(\.[0-9]{1,8})?$")
    miss: str = Field(pattern=r"^[0-9]{1,7}(\.[0-9]{1,8})?$")
    output: str = Field(pattern=r"^[0-9]{1,7}(\.[0-9]{1,8})?$")
    price_date: str = Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
    max_tokens: int = Field(default=1024, ge=128, le=8192)
    provider: Literal["deepseek"] = "deepseek"
    protocol: Literal["action-v1"] = "action-v1"
    price_source: Literal["manual"] = "manual"

    @model_validator(mode="after")
    def verify_prices(self):
        if date.fromisoformat(self.price_date) > date.today():
            raise ValueError("价格日期不可晚于本机日期")
        if min(Decimal(x) for x in [self.cap, self.hit, self.miss, self.output]) <= 0:
            raise ValueError("费率和预算须为正数")
        return self


class Reconcile(Strict):
    request: str = Field(pattern=r"^[a-f0-9]{32}$")
    version: int = Field(ge=0)
    currency: Literal["CNY", "USD"]
    actual: str = Field(pattern=r"^[0-9]{1,7}(\.[0-9]{1,14})?$")
    confirmed: Literal[True]


class Config(Strict):
    title: str = Field(default="六人配送实验", min_length=1, max_length=32)
    case: str = Field(default="T1", min_length=1, max_length=24)
    members: int = Field(default=6, ge=1, le=6)
    limit: int = Field(default=20, ge=1, le=100)
    budget: int = Field(default=120, ge=1, le=600)
    isolation: bool = False
    memory: Literal["short", "long"] = "long"
    schedule: Literal["fixed", "event", "hybrid"] = "fixed"
    profiles: dict[str, Profile] = Field(default_factory=dict, max_length=6)
    live: LiveConfig | None = None
    allow_chat: bool = False
    chat_rounds: int = Field(default=2, ge=1, le=20)

    @model_validator(mode="after")
    def check_members(self):
        if set(self.profiles) - {f"A{i:02}" for i in range(1, self.members + 1)}:
            raise ValueError("对照设置包含不存在的成员")
        if self.allow_chat and (self.isolation or self.members < 2):
            raise ValueError("单人或隔离条件不能开放闲聊")
        return self


class Command(Strict):
    op: Literal["step", "start", "pause", "stop", "resolve", "clockout", "clockin"]
    version: int = Field(ge=0)
    key: str = Field(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    paid: bool = False
    interval: float = Field(default=1.5, ge=0.2, le=30)


class Post(Strict):
    kind: Literal["POST"]
    text: str = Field(min_length=1, max_length=800)
    reply: str | None = Field(None, pattern=r"^(A[0-9]{2}|研究者)$")


class Speech(Strict):
    kind: Literal["SPEAK"]
    text: str = Field(min_length=1, max_length=800)
    plan: Any


class Comment(Strict):
    """无提案的会议意见和休息时的闲聊均不进入可采纳名单。"""

    kind: Literal["COMMENT", "CHAT"]
    text: str = Field(min_length=1, max_length=800)


class Message(Strict):
    kind: Literal["NOTE"]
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


ACTION = TypeAdapter(Post | Speech | Comment | Message | Save | TestPlan | Wait)


class Conflict(Exception):
    """命令或提交不再适用于当前世界，客户端应刷新。"""


class Direction(Strict):
    """研究者只在轮次边界下达指令。方案从本次会议已验算的发言中选择。"""

    op: Literal["board", "assign", "meet", "decide", "close", "rest", "break", "work"]
    key: str = Field(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    version: int = Field(ge=0)
    text: str = Field(min_length=1, max_length=400)
    target: str | None = Field(None, pattern=r"^A[0-9]{2}$")
    proposal: int | None = Field(None, ge=1)
