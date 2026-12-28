"""本地电视头像只存外观选项。与实验库分开，重开桌面版、端口变化也能读回。"""

from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import FastAPI, HTTPException
from pydantic import Field, ValidationError

from app.core.contracts import Strict


class Appearance(Strict):
    # 与前端的封闭调色板对应。拒绝自由文本、网址和角色或权限字段。
    style: int = Field(default=0, ge=0, le=4)
    hair: int = Field(default=0, ge=0, le=5)
    skin: int = Field(default=1, ge=0, le=4)
    shirt: int = Field(default=0, ge=0, le=5)
    glasses: bool = True


def register_appearance(api: FastAPI, path: Path):
    @api.get("/api/appearance")
    async def get_appearance() -> Appearance:
        # 独立偏好损坏时回退到默认形象，避免影响主界面和已有实验。
        try:
            return Appearance.model_validate_json(path.read_bytes())
        except (OSError, ValidationError):
            return Appearance()

    @api.post("/api/appearance")
    async def save_appearance(value: Appearance) -> Appearance:
        # 同目录写完再原子替换。写入失败时保留上次成功的形象。
        try:
            with TemporaryDirectory(dir=path.parent) as root:
                draft = Path(root) / "appearance.json"
                draft.write_text(value.model_dump_json(), encoding="utf-8")
                draft.replace(path)
        except OSError as exc:
            raise HTTPException(500, "无法保存本机形象，请检查数据目录是否可写") from exc
        return value
