from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.exceptions import HTTPException as FastAPIHTTPException
from sqlalchemy import select
from app.core.config import get_settings
from app.core.errors import DEFAULT_CODES
from app.core.security import decode_token
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models.user import User, UserRole
from app.routers.auth import router as auth_router
from app.routers.bookings import router as bookings_router
from app.routers.info import router as info_router
from app.routers.rooms import router as rooms_router

app = FastAPI(title='Room Booking Service', version='1.0.0')
app.include_router(info_router)
app.include_router(auth_router)
app.include_router(rooms_router)
app.include_router(bookings_router)


@app.exception_handler(FastAPIHTTPException)
async def http_exception_handler(request: Request, exc: FastAPIHTTPException):
    if isinstance(exc.detail, dict) and 'code' in exc.detail and 'message' in exc.detail:
        payload = exc.detail
    else:
        code = DEFAULT_CODES.get(exc.status_code, 'INTERNAL_ERROR')
        payload = {'code': code, 'message': str(exc.detail)}
    return JSONResponse(status_code=exc.status_code, content={'error': payload})


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={'error': {'code': 'INVALID_REQUEST', 'message': 'invalid request'}},
    )


@app.exception_handler(Exception)
async def unexpected_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={'error': {'code': 'INTERNAL_ERROR', 'message': 'internal server error'}},
    )


@app.on_event('startup')
def on_startup():
    Base.metadata.create_all(bind=engine)
    settings = get_settings()
    db = SessionLocal()
    try:
        for user_id, email, role in [
            (settings.admin_fixed_user_id, 'admin@example.com', UserRole.admin),
            (settings.user_fixed_user_id, 'user@example.com', UserRole.user),
        ]:
            if db.get(User, user_id) is None:
                db.add(User(id=user_id, email=email, role=role))
        db.commit()
    finally:
        db.close()
