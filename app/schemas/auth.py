from __future__ import annotations

from typing import Literal
from datetime import datetime
from pydantic import BaseModel, Field
from app.schemas.common import CamelModel


class DummyLoginRequest(BaseModel):
    role: Literal['admin', 'user']


class TokenResponse(BaseModel):
    token: str


class UserOut(CamelModel):
    id: str
    email: str
    role: Literal['admin', 'user']
    created_at: datetime | None = Field(default=None, alias='createdAt')


class RegisterRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    role: Literal['admin', 'user']


class RegisterResponse(BaseModel):
    user: UserOut


class LoginRequest(BaseModel):
    email: str
    password: str
