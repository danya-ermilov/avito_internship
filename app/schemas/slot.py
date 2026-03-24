from __future__ import annotations

from datetime import date, datetime
from pydantic import BaseModel, Field
from app.schemas.common import CamelModel


class SlotOut(CamelModel):
    id: str
    room_id: str = Field(alias='roomId')
    start: datetime
    end: datetime


class SlotsListResponse(BaseModel):
    slots: list[SlotOut]
