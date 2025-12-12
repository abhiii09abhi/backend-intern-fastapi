# app/routers/user_router.py

from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from bson import ObjectId

from app.dependencies import get_current_user, require_role
from app.db.client import get_master_db
from app.services.auth_service import hash_password, verify_password, create_access_token
from app.db.master_repo import get_organization_by_name

router = APIRouter(prefix="/tenant/users", tags=["tenant-users"])


# ----------------------------------------------------
# Helper: return tenant users collection
# ----------------------------------------------------
def _users_collection_for(org_doc: dict):
    coll_name = f"{org_doc['collection_name']}_users"
    db = get_master_db()
    return db[coll_name]


# ----------------------------------------------------
# Pydantic Schemas
# ----------------------------------------------------
class CreateUserRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    role: str = Field("user")


class UserResponse(BaseModel):
    _id: str
    email: EmailStr
    role: str


class LoginWithOrgRequest(BaseModel):
    org_name: str
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


# ----------------------------------------------------
# ADMIN: Create tenant user
# ----------------------------------------------------
@router.post("/create", response_model=UserResponse)
async def create_tenant_user(payload: CreateUserRequest, user=Depends(require_role("admin"))):
    org_doc = user["org_doc"]
    coll = _users_collection_for(org_doc)

    # check duplicate
    existing = await coll.find_one({"email": payload.email})
    if existing:
        raise HTTPException(400, "Email already exists")

    pwd_hash = hash_password(payload.password)
    doc = {
        "email": payload.email,
        "password_hash": pwd_hash,
        "role": payload.role,
        "created_at": None,
    }

    res = await coll.insert_one(doc)
    return UserResponse(_id=str(res.inserted_id), email=payload.email, role=payload.role)


# ----------------------------------------------------
# TENANT USER LOGIN (Corrected)
# ----------------------------------------------------
@router.post("/login", response_model=TokenResponse)
async def tenant_user_login(payload: LoginWithOrgRequest):
    org_doc = await get_organization_by_name(payload.org_name)
    if not org_doc:
        raise HTTPException(404, "Organization not found")

    coll = _users_collection_for(org_doc)

    user_doc = await coll.find_one({"email": payload.email})
    if not user_doc:
        raise HTTPException(401, "Invalid credentials")

    if not verify_password(payload.password, user_doc["password_hash"]):
        raise HTTPException(401, "Invalid credentials")

    subject = {
        "user_id": str(user_doc["_id"]),
        "org_name": payload.org_name,
        "role": user_doc.get("role", "user"),
    }

    token = create_access_token(subject)

    return TokenResponse(access_token=token, expires_in=3000)


# ----------------------------------------------------
# LIST TENANT USERS (admin only)
# ----------------------------------------------------
@router.get("/", response_model=List[UserResponse])
async def list_tenant_users(user=Depends(require_role("admin"))):
    org_doc = user["org_doc"]
    coll = _users_collection_for(org_doc)

    users = await coll.find({}).to_list(1000)
    out = []
    for u in users:
        out.append(UserResponse(
            _id=str(u["_id"]),
            email=u["email"],
            role=u.get("role", "user")
        ))
    return out


# ----------------------------------------------------
# UPDATE tenant user role (admin only)
# ----------------------------------------------------
@router.put("/{user_id}/role", response_model=UserResponse)
async def update_user_role(user_id: str, payload: dict, user=Depends(require_role("admin"))):
    org_doc = user["org_doc"]
    coll = _users_collection_for(org_doc)

    try:
        oid = ObjectId(user_id)
    except:
        raise HTTPException(400, "Invalid ObjectId")

    new_role = payload.get("role")
    if not new_role:
        raise HTTPException(400, "Missing role")

    updated = await coll.find_one_and_update(
        {"_id": oid},
        {"$set": {"role": new_role}},
        return_document=True
    )
    if not updated:
        raise HTTPException(404, "User not found")

    return UserResponse(
        _id=str(updated["_id"]),
        email=updated["email"],
        role=updated.get("role", "user")
    )


# ----------------------------------------------------
# DELETE tenant user
# ----------------------------------------------------
@router.delete("/{user_id}", status_code=status.HTTP_200_OK)
async def delete_user(user_id: str, user=Depends(require_role("admin"))):
    org_doc = user["org_doc"]
    coll = _users_collection_for(org_doc)

    try:
        oid = ObjectId(user_id)
    except:
        raise HTTPException(400, "Invalid ObjectId")

    deleted = await coll.find_one_and_delete({"_id": oid})
    if not deleted:
        raise HTTPException(404, "User not found")

    return {"detail": "User deleted", "id": user_id}
