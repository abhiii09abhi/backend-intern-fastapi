# app/dependencies.py
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt

from app.config import settings
from app.db.master_repo import get_organization_by_name

security = HTTPBearer(auto_error=False)


# app/dependencies.py (replace get_current_admin)
async def get_current_admin(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        admin_id = payload.get("admin_id")
        org_name = payload.get("org_name")
        role = payload.get("role")
        if role != "admin" or not admin_id or not org_name:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin token")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    org = await get_organization_by_name(org_name)
    if not org:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Organization not found")

    return {"admin_id": admin_id, "org_name": org_name, "org_doc": org, "role": "admin"}


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        role = payload.get("role")
        org_name = payload.get("org_name")
        if not role or not org_name:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    org = await get_organization_by_name(org_name)
    if not org:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Organization not found")

    resp = {"role": role, "org_name": org_name, "org_doc": org}
    if role == "admin":
        resp["admin_id"] = payload.get("admin_id")
    else:
        resp["user_id"] = payload.get("user_id")
    return resp



def require_role(required_role: str):
    """
    Dependency factory for role enforcement (admin-only or role-based).
    Use like: Depends(require_role("admin")) or Depends(require_role("editor"))
    """
    async def _role_checker(user = Depends(get_current_user)):
        # allow admin to bypass (admin has all permissions)
        if user.get("role") == "admin":
            return user
        if user.get("role") != required_role:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return user
    return _role_checker
