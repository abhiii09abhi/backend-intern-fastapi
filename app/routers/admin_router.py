# app/routers/admin_router.py

from typing import Optional
from fastapi import APIRouter, Body, HTTPException, status
from pydantic import BaseModel, EmailStr, Field

from app.db.master_repo import get_organization_by_name, get_organization_by_admin_email
from app.services.auth_service import verify_password, create_access_token
from app.models.pydantic_models import TokenResponse
from app.config import settings

router = APIRouter(tags=["Admin"])


class AdminLoginRequest(BaseModel):
    organization_name: Optional[str] = Field(None, description="Organization name (optional if using email)")
    email: Optional[EmailStr] = Field(None, description="Admin email (optional if using organization_name)")
    password: str


@router.post("/admin/login", response_model=TokenResponse)
async def admin_login(payload: AdminLoginRequest = Body(...)):
    """
    Login by either organization_name + password OR email + password.
    If both organization_name and email provided, it prefers email lookup.
    """
    org_name = (payload.organization_name or "").strip()
    email = (payload.email or "").strip().lower()
    password = payload.password

    if not email and not org_name:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail="Either 'email' or 'organization_name' is required")

    # Resolve organization document: prefer email if present
    org_doc = None
    if email:
        org_doc = await get_organization_by_admin_email(email)
    else:
        org_doc = await get_organization_by_name(org_name)

    if not org_doc:
        # do not reveal which part failed — return 401
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    # Find stored hash in common locations (prefer nested admin subdoc)
    stored_hash = None
    admin_email = None
    admin_id = None

    if isinstance(org_doc.get("admin"), dict):
        admin_sub = org_doc["admin"]
        stored_hash = admin_sub.get("password_hash") or stored_hash
        admin_email = admin_sub.get("email") or admin_email
        admin_id = admin_sub.get("admin_id") or admin_id

    # fallback keys
    stored_hash = stored_hash or org_doc.get("admin_password_hash") or org_doc.get("password_hash")
    admin_email = admin_email or org_doc.get("admin_email")
    admin_id = admin_id or org_doc.get("admin_id")

    if not stored_hash or not verify_password(password, stored_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    # Create token subject
    subject = {
        "org_name": org_doc["organization_name"],
        "admin_id": str(admin_id) if admin_id else "",
        "role": "admin",
        "admin_email": admin_email or ""
    }

    token = create_access_token(subject)

    return TokenResponse(access_token=token, token_type="bearer", expires_in=settings.JWT_EXPIRE_MINUTES)
