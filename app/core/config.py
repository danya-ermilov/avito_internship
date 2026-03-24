from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    database_url: str = 'sqlite:///./app.db'
    jwt_secret: str = 'dev-secret'
    jwt_algorithm: str = 'HS256'
    access_token_expire_minutes: int = 60 * 24
    slot_generation_days: int = 60
    admin_fixed_user_id: str = '11111111-1111-1111-1111-111111111111'
    user_fixed_user_id: str = '22222222-2222-2222-2222-222222222222'
    service_name: str = 'room-booking-service'
    service_version: str = '1.0.0'


@lru_cache
def get_settings() -> Settings:
    return Settings()
