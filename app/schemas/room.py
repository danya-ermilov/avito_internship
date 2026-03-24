from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field
from app.schemas.common import CamelModel


class RoomCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    capacity: int | None = Field(default=None, ge=1)


class RoomOut(CamelModel):
    id: str
    name: str
    description: str | None = None
    capacity: int | None = None
    created_at: datetime | None = Field(default=None, alias='createdAt')


class RoomWrapper(BaseModel):
    room: RoomOut


class RoomsListResponse(BaseModel):
    rooms: list[RoomOut]
