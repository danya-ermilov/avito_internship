from __future__ import annotations

from datetime import datetime
from typing import Literal
from datetime import datetime
from pydantic import BaseModel, Field
from app.schemas.common import CamelModel


class BookingCreate(BaseModel):
    slot_id: str = Field(alias='slotId')
    create_conference_link: bool = Field(default=False, alias='createConferenceLink')


class BookingOut(CamelModel):
    id: str
    slot_id: str = Field(alias='slotId')
    user_id: str = Field(alias='userId')
    status: Literal['active', 'cancelled']
    conference_link: str | None = Field(default=None, alias='conferenceLink')
    created_at: datetime = Field(alias='createdAt')
    cancelled_at: datetime | None = Field(default=None, alias='cancelledAt')


class BookingWrapper(BaseModel):
    booking: BookingOut


class PaginationOut(CamelModel):
    page: int
    page_size: int = Field(alias='pageSize')
    total: int


class BookingsListResponse(BaseModel):
    bookings: list[BookingOut]
    pagination: PaginationOut


class MyBookingsResponse(BaseModel):
    bookings: list[BookingOut]
