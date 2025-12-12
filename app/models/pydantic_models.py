# app/models/pydantic_models.py
from pydantic import BaseModel, EmailStr, Field
from typing import Optional


class OrgCreateRequest(BaseModel):
    organization_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6)


class OrgUpdateRequest(BaseModel):
    new_organization_name: Optional[str] = Field(None, min_length=2, max_length=100)
    connection_details: Optional[dict] = None
    # Optional flag to drop old collection after successful migration
    drop_old_collection: Optional[bool] = False


class OrgResponse(BaseModel):
    _id: Optional[str]
    organization_name: str
    collection_name: str
    created_at: Optional[str]


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
