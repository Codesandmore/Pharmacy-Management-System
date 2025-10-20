from pydantic import BaseModel
from typing import Optional, Tuple


class LocationEncodeRequest(BaseModel):
    cabinet: int
    drawer: int
    box: int


class LocationDecodeRequest(BaseModel):
    location_code: str


class LocationEncodeResponse(BaseModel):
    location_code: str


class LocationDecodeResponse(BaseModel):
    cabinet: int
    drawer: int
    box: int


class LocationValidateRequest(BaseModel):
    location_code: str


class LocationValidateResponse(BaseModel):
    is_valid: bool
    error_message: Optional[str] = None