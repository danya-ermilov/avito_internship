from __future__ import annotations

import uuid
from datetime import time
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models.room import Room
from app.models.schedule import Schedule
from app.models.user import User, UserRole
from app.services.slot_generator import generate_slots_for_schedule


def seed():
    Base.metadata.create_all(bind=engine)
    settings = get_settings()
    db = SessionLocal()
    try:
        admin = db.get(User, settings.admin_fixed_user_id)
        if admin is None:
            db.add(User(id=settings.admin_fixed_user_id, email='admin@example.com', role=UserRole.admin))
        user = db.get(User, settings.user_fixed_user_id)
        if user is None:
            db.add(User(id=settings.user_fixed_user_id, email='user@example.com', role=UserRole.user))
        db.flush()
        room = db.query(Room).filter(Room.name == 'Seed Room').first()
        if room is None:
            room = Room(id=str(uuid.uuid4()), name='Seed Room', description='Seed data room', capacity=8)
            db.add(room)
            db.flush()
            schedule = Schedule(
                id=str(uuid.uuid4()),
                room_id=room.id,
                weekdays=[1, 2, 3, 4, 5],
                start_time=time(9, 0),
                end_time=time(18, 0),
            )
            db.add(schedule)
            db.flush()
            generate_slots_for_schedule(db, schedule, settings.slot_generation_days)
        db.commit()
    finally:
        db.close()


if __name__ == '__main__':
    seed()
