from __future__ import annotations

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.errors import api_error
from app.core.security import require_role
from app.db.session import get_db
from app.models.booking import Booking, BookingStatus
from app.models.slot import Slot
from app.models.user import User, UserRole
from app.schemas.booking import (
    BookingCreate,
    BookingOut,
    BookingWrapper,
    BookingsListResponse,
    MyBookingsResponse,
    PaginationOut,
)
from app.services.booking_service import BookingService

router = APIRouter(prefix='/bookings', tags=['Bookings'])
service = BookingService()


def _booking_out(booking: Booking) -> BookingOut:
    return BookingOut(
        id=booking.id,
        slot_id=booking.slot_id,
        user_id=booking.user_id,
        status=booking.status.value if hasattr(booking.status, 'value') else booking.status,
        conference_link=booking.conference_link,
        created_at=booking.created_at,
        cancelled_at=booking.cancelled_at,
    )


@router.post('/create', response_model=BookingWrapper, status_code=status.HTTP_201_CREATED)
def create_booking(payload: BookingCreate, db: Session = Depends(get_db), user: User = Depends(require_role(UserRole.user))):
    booking = service.create_booking(db, current_user=user, slot_id=payload.slot_id, create_conference_link=payload.create_conference_link)
    db.commit()
    db.refresh(booking)
    return BookingWrapper(booking=_booking_out(booking))


@router.get('/list', response_model=BookingsListResponse)
def list_bookings(
    page: int = Query(1, ge=1),
    pageSize: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    _user: User = Depends(require_role(UserRole.admin)),
):
    total = db.query(func.count(Booking.id)).scalar() or 0
    offset = (page - 1) * pageSize
    items = db.query(Booking).order_by(Booking.created_at.desc()).offset(offset).limit(pageSize).all()
    return BookingsListResponse(
        bookings=[_booking_out(item) for item in items],
        pagination=PaginationOut(page=page, page_size=pageSize, total=total),
    )


@router.get('/my', response_model=MyBookingsResponse)
def my_bookings(db: Session = Depends(get_db), user: User = Depends(require_role(UserRole.user))):
    now = datetime.now(timezone.utc)
    bookings = (
        db.query(Booking)
        .join(Slot, Booking.slot_id == Slot.id)
        .filter(Booking.user_id == user.id, Slot.start_at > now)
        .order_by(Slot.start_at.asc())
        .all()
    )
    return MyBookingsResponse(bookings=[_booking_out(item) for item in bookings])


@router.post('/{bookingId}/cancel', response_model=BookingWrapper)
def cancel_booking(bookingId: str, db: Session = Depends(get_db), user: User = Depends(require_role(UserRole.user))):
    booking = service.cancel_booking(db, current_user=user, booking_id=bookingId)
    db.commit()
    db.refresh(booking)
    return BookingWrapper(booking=_booking_out(booking))
