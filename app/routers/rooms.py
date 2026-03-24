from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.core.errors import api_error
from app.core.security import require_role
from app.db.session import get_db
from app.models.booking import Booking, BookingStatus
from app.models.room import Room
from app.models.schedule import Schedule
from app.models.slot import Slot
from app.models.user import UserRole
from app.schemas.room import RoomCreate, RoomOut, RoomWrapper, RoomsListResponse
from app.schemas.schedule import ScheduleCreate, ScheduleOut, ScheduleWrapper
from app.schemas.slot import SlotOut, SlotsListResponse
from app.services.slot_generator import generate_slots_for_schedule

router = APIRouter(prefix='/rooms', tags=['Rooms'])


def _room_out(room: Room) -> RoomOut:
    return RoomOut(
        id=room.id,
        name=room.name,
        description=room.description,
        capacity=room.capacity,
        created_at=room.created_at,
    )


def _schedule_out(schedule: Schedule) -> ScheduleOut:
    return ScheduleOut(
        id=schedule.id,
        room_id=schedule.room_id,
        days_of_week=schedule.weekdays,
        start_time=schedule.start_time,
        end_time=schedule.end_time,
        created_at=schedule.created_at,
    )


def _slot_out(slot: Slot) -> SlotOut:
    return SlotOut(
        id=slot.id,
        room_id=slot.room_id,
        start=slot.start_at,
        end=slot.end_at,
    )


@router.get('/list', response_model=RoomsListResponse)
def list_rooms(db: Session = Depends(get_db), _user=Depends(require_role(UserRole.admin, UserRole.user))):
    rooms = db.query(Room).order_by(Room.created_at.asc()).all()
    return RoomsListResponse(rooms=[_room_out(room) for room in rooms])


@router.post('/create', response_model=RoomWrapper, status_code=status.HTTP_201_CREATED)
def create_room(payload: RoomCreate, db: Session = Depends(get_db), _user=Depends(require_role(UserRole.admin))):
    room = Room(id=str(uuid.uuid4()), name=payload.name, description=payload.description, capacity=payload.capacity)
    db.add(room)
    db.commit()
    db.refresh(room)
    return RoomWrapper(room=_room_out(room))


@router.post('/{roomId}/schedule/create', response_model=ScheduleWrapper, status_code=status.HTTP_201_CREATED)
def create_schedule(roomId: str, payload: ScheduleCreate, db: Session = Depends(get_db), _user=Depends(require_role(UserRole.admin))):
    room = db.get(Room, roomId)
    if room is None:
        raise api_error('ROOM_NOT_FOUND', 'room not found', status.HTTP_404_NOT_FOUND)
    if room.schedule is not None:
        raise api_error('SCHEDULE_EXISTS', 'schedule for this room already exists and cannot be changed', status.HTTP_409_CONFLICT)

    schedule = Schedule(
        id=str(uuid.uuid4()),
        room_id=roomId,
        weekdays=payload.days_of_week,
        start_time=payload.start_time,
        end_time=payload.end_time,
    )
    db.add(schedule)
    db.flush()
    generate_slots_for_schedule(db, schedule, get_settings().slot_generation_days)
    db.commit()
    db.refresh(schedule)
    return ScheduleWrapper(schedule=_schedule_out(schedule))


@router.get('/{roomId}/slots/list', response_model=SlotsListResponse)
def list_slots(roomId: str, date: date = Query(...), db: Session = Depends(get_db), _user=Depends(require_role(UserRole.admin, UserRole.user))):
    room = db.get(Room, roomId)
    if room is None:
        raise api_error('ROOM_NOT_FOUND', 'room not found', status.HTTP_404_NOT_FOUND)

    day_start = datetime.combine(date, datetime.min.time(), tzinfo=timezone.utc)
    day_end = day_start + timedelta(days=1)
    now = datetime.now(timezone.utc)

    slots = (
        db.query(Slot)
        .outerjoin(Booking, Booking.id == Slot.booking_id)
        .filter(Slot.room_id == roomId, Slot.start_at >= day_start, Slot.start_at < day_end, Slot.booking_id.is_(None), Slot.start_at > now)
        .order_by(Slot.start_at.asc())
        .all()
    )
    return SlotsListResponse(slots=[_slot_out(slot) for slot in slots])
