from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import String, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
from app.db.types import UTCDateTime


class Room(Base):
    __tablename__ = 'rooms'

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=lambda: datetime.now(timezone.utc))

    schedule = relationship('Schedule', back_populates='room', uselist=False, cascade='all, delete-orphan')
    slots = relationship('Slot', back_populates='room', cascade='all, delete-orphan')
