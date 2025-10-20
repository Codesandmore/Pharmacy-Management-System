from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class ErrorResponse(BaseModel):
    detail: str
    error_code: Optional[str] = None


class PaginationParams(BaseModel):
    skip: int = 0
    limit: int = 100


class PaginatedResponse(BaseModel):
    items: List[dict]
    total: int
    skip: int
    limit: int
    has_more: bool