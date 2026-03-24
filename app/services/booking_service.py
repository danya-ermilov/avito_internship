from __future__ import annotations

from datetime import datetime, timezone
import uuid
from fastapi import HTTPException, status
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session
from app.core.errors import api_error
from app.models.booking import Booking, BookingStatus
from app.models.slot import Slot
from app.models.user import User
from app.services.conference_service import ConferenceService


class BookingService:
    def __init__(self, conference_service: ConferenceService | None = None):
        self.conference_service = conference_service or ConferenceService()

    def create_booking(self, db: Session, *, current_user: User, slot_id: str, create_conference_link: bool = False) -> Booking:
        slot = db.execute(select(Slot).where(Slot.id == slot_id).with_for_update()).scalar_one_or_none()
        if slot is None:
            raise api_error('SLOT_NOT_FOUND', 'slot not found', status.HTTP_404_NOT_FOUND)

        now = datetime.now(timezone.utc)
        slot_start = slot.start_at if slot.start_at.tzinfo else slot.start_at.replace(tzinfo=timezone.utc)
        if slot_start <= now:
            raise api_error('INVALID_REQUEST', 'cannot book a slot in the past', status.HTTP_400_BAD_REQUEST)

        if slot.booking_id is not None:
            existing = db.get(Booking, slot.booking_id)
            if existing is not None and existing.status == BookingStatus.active:
                raise api_error('SLOT_ALREADY_BOOKED', 'slot is already booked', status.HTTP_409_CONFLICT)

        booking = Booking(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            slot_id=slot_id,
            status=BookingStatus.active,
            created_at=now,
        )
        if create_conference_link:
            booking.conference_link = self.conference_service.create_link(booking.id)

        db.add(booking)
        db.flush()
        slot.booking_id = booking.id
        db.flush()
        return booking

    def cancel_booking(self, db: Session, *, current_user: User, booking_id: str) -> Booking:
        booking = db.get(Booking, booking_id)
        if booking is None:
            raise api_error('BOOKING_NOT_FOUND', 'booking not found', status.HTTP_404_NOT_FOUND)
        if booking.user_id != current_user.id:
            raise api_error('FORBIDDEN', 'cannot cancel another user\'s booking', status.HTTP_403_FORBIDDEN)

        if booking.status == BookingStatus.cancelled:
            return booking

        booking.status = BookingStatus.cancelled
        booking.cancelled_at = datetime.now(timezone.utc)
        slot = db.get(Slot, booking.slot_id)
        if slot is not None and slot.booking_id == booking.id:
            slot.booking_id = None
        db.flush()
        return booking
