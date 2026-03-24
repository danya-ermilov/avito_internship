from __future__ import annotations

from datetime import datetime, time, timedelta, timezone
import uuid
from sqlalchemy.orm import Session
from app.models.schedule import Schedule
from app.models.slot import Slot

SLOT_DURATION_MINUTES = 30


def generate_slots_for_schedule(db: Session, schedule: Schedule, horizon_days: int) -> int:
    created = 0
    today = datetime.now(timezone.utc).date()
    end_date = today + timedelta(days=horizon_days)
    current = today
    while current <= end_date:
        if current.weekday() + 1 in schedule.weekdays:
            start_dt = datetime.combine(current, schedule.start_time, tzinfo=timezone.utc)
            end_dt = datetime.combine(current, schedule.end_time, tzinfo=timezone.utc)
            cursor = start_dt
            while cursor + timedelta(minutes=SLOT_DURATION_MINUTES) <= end_dt:
                db.add(
                    Slot(
                        id=str(uuid.uuid4()),
                        room_id=schedule.room_id,
                        start_at=cursor,
                        end_at=cursor + timedelta(minutes=SLOT_DURATION_MINUTES),
                    )
                )
                created += 1
                cursor += timedelta(minutes=SLOT_DURATION_MINUTES)
        current += timedelta(days=1)
    return created
