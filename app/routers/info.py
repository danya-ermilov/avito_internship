from fastapi import APIRouter
from app.core.config import get_settings
from app.schemas.info import InfoOut

router = APIRouter()


@router.api_route('/_info', methods=['GET'], include_in_schema=True, response_model=InfoOut)
def info():
    settings = get_settings()
    return InfoOut(service=settings.service_name, version=settings.service_version, status='ok')
