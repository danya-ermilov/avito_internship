from __future__ import annotations

from fastapi import HTTPException, status


DEFAULT_CODES = {
    status.HTTP_400_BAD_REQUEST: 'INVALID_REQUEST',
    status.HTTP_401_UNAUTHORIZED: 'UNAUTHORIZED',
    status.HTTP_403_FORBIDDEN: 'FORBIDDEN',
    status.HTTP_404_NOT_FOUND: 'NOT_FOUND',
    status.HTTP_409_CONFLICT: 'INVALID_REQUEST',
    status.HTTP_500_INTERNAL_SERVER_ERROR: 'INTERNAL_ERROR',
}


def api_error(code: str, message: str, status_code: int) -> HTTPException:
    return HTTPException(status_code=status_code, detail={'code': code, 'message': message})
