from __future__ import annotations

import uuid
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.core.errors import api_error
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.auth import DummyLoginRequest, LoginRequest, RegisterRequest, RegisterResponse, TokenResponse, UserOut

router = APIRouter(tags=['auth'])


@router.post('/dummyLogin', response_model=TokenResponse)
def dummy_login(payload: DummyLoginRequest, db: Session = Depends(get_db)):
    settings = get_settings()
    if payload.role == 'admin':
        user_id = settings.admin_fixed_user_id
        email = 'admin@example.com'
        role = UserRole.admin
    else:
        user_id = settings.user_fixed_user_id
        email = 'user@example.com'
        role = UserRole.user

    user = db.get(User, user_id)
    if user is None:
        user = User(id=user_id, email=email, role=role)
        db.add(user)
        db.commit()
    token = create_access_token(user_id=user_id, role=role.value)
    return TokenResponse(token=token)


@router.post('/register', response_model=RegisterResponse)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing is not None:
        raise api_error('INVALID_REQUEST', 'email already registered', status.HTTP_400_BAD_REQUEST)

    user = User(
        id=str(uuid.uuid4()),
        email=payload.email,
        role=UserRole(payload.role),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return RegisterResponse(user=UserOut(id=user.id, email=user.email, role=user.role.value, created_at=user.registered_at))


@router.post('/login', response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or user.password_hash is None or not verify_password(payload.password, user.password_hash):
        raise api_error('UNAUTHORIZED', 'invalid credentials', status.HTTP_401_UNAUTHORIZED)
    return TokenResponse(token=create_access_token(user_id=user.id, role=user.role.value))
