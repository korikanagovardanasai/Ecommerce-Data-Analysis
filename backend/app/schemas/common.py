from pydantic import BaseModel
from typing import Optional

class HealthResponse(BaseModel):
    status: str
    database: str
    ml_models: dict
    version: str

class ErrorResponse(BaseModel):
    detail: str
    status_code: int

class PaginationParams(BaseModel):
    page: int = 1
    page_size: int = 20
    search: Optional[str] = None
    sort_by: Optional[str] = None
    sort_order: Optional[str] = 'asc'
