from __future__ import annotations

from datetime import datetime
from sqlalchemy import String, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
from app.db.types import UTCDateTime


class Slot(Base):
    __tablename__ = 'slots'
    __table_args__ = (
        Index('ix_slots_room_start', 'room_id', 'start_at'),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    room_id: Mapped[str] = mapped_column(String(36), ForeignKey('rooms.id', ondelete='CASCADE'), nullable=False, index=True)
    start_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, index=True)
    end_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, index=True)
    booking_id: Mapped[str | None] = mapped_column(String(36), ForeignKey('bookings.id', ondelete='SET NULL'), unique=True, nullable=True)

    room = relationship('Room', back_populates='slots')
    booking = relationship('Booking', foreign_keys=[booking_id], post_update=True)
