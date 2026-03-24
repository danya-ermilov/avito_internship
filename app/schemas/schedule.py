from __future__ import annotations

from datetime import datetime, time
from pydantic import BaseModel, Field, field_validator
from app.schemas.common import CamelModel


class ScheduleCreate(BaseModel):
    days_of_week: list[int] = Field(alias='daysOfWeek', min_length=1)
    start_time: time = Field(alias='startTime')
    end_time: time = Field(alias='endTime')

    @field_validator('days_of_week')
    @classmethod
    def validate_days(cls, value: list[int]) -> list[int]:
        if len(set(value)) != len(value):
            raise ValueError('daysOfWeek must be unique')
        for day in value:
            if day < 1 or day > 7:
                raise ValueError('daysOfWeek must contain values from 1 to 7')
        return value

    @field_validator('end_time')
    @classmethod
    def validate_range(cls, end_time: time, info):
        start_time = info.data.get('start_time')
        if start_time is not None and end_time <= start_time:
            raise ValueError('endTime must be greater than startTime')
        return end_time


class ScheduleOut(CamelModel):
    id: str
    room_id: str = Field(alias='roomId')
    days_of_week: list[int] = Field(alias='daysOfWeek')
    start_time: time = Field(alias='startTime')
    end_time: time = Field(alias='endTime')
    created_at: datetime = Field(alias='createdAt')


class ScheduleWrapper(BaseModel):
    schedule: ScheduleOut
