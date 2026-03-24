from pydantic import BaseModel


class InfoOut(BaseModel):
    status: str = 'ok'
    service: str
    version: str
