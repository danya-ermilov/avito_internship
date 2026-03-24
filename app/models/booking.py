from __future__ import annotations

import enum
from datetime import datetime, timezone
from sqlalchemy import String, Enum, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
from app.db.types import UTCDateTime


class BookingStatus(str, enum.Enum):
    active = 'active'
    cancelled = 'cancelled'


class Booking(Base):
    __tablename__ = 'bookings'

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    slot_id: Mapped[str] = mapped_column(String(36), ForeignKey('slots.id', ondelete='CASCADE'), nullable=False, index=True)
    status: Mapped[BookingStatus] = mapped_column(Enum(BookingStatus, name='booking_status'), nullable=False, default=BookingStatus.active)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=lambda: datetime.now(timezone.utc))
    cancelled_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    conference_link: Mapped[str | None] = mapped_column(Text, nullable=True)

    user = relationship('User', back_populates='bookings')
    slot = relationship('Slot', foreign_keys=[slot_id])
