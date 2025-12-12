# app/models/tenant_models.py
from pydantic import BaseModel, Field
from typing import Optional, Any


class TenantItemCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    price: Optional[float] = None
    category: Optional[str] = Field(None, max_length=100)
    metadata: Optional[dict] = None  # free-form additional data


class TenantItemUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    price: Optional[float] = None
    category: Optional[str] = Field(None, max_length=100)
    metadata: Optional[dict] = None


class TenantItemsQueryParams(BaseModel):
    page: int = Field(1, ge=1)
    size: int = Field(20, ge=1, le=500)
    sort_by: Optional[str] = Field(None, max_length=64)
    # pydantic v2 uses `pattern` instead of the removed `regex` kwarg
    sort_dir: Optional[str] = Field("desc", pattern=r"^(asc|desc)$")
    filter_field: Optional[str] = None
    filter_value: Optional[Any] = None
    q: Optional[str] = None  # free text search
