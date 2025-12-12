# app/routers/org_router.py

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.config import settings
from app.db.client import (
    get_master_db,
    ensure_tenant_indexes,
    aggregate_out_collection,
    copy_collection_in_batches,
)
from app.db.master_repo import (
    create_organization_record,
    get_organization_by_name,
    update_organization,
    delete_organization_by_name,
)
from app.models.pydantic_models import OrgCreateRequest, OrgResponse, OrgUpdateRequest
from app.services.auth_service import hash_password
from app.dependencies import get_current_admin


router = APIRouter(prefix="/org", tags=["Organization"])


# -----------------------------
# Utility Helpers
# -----------------------------
def _slugify_org_name(name: str) -> str:
    cleaned = "".join(c if c.isalnum() or c == " " else "_" for c in name)
    return "org_" + "_".join(cleaned.lower().strip().split())


async def _ensure_tenant_collection(collection_name: str) -> None:
    db = get_master_db()
    coll = db[collection_name]
    try:
        await coll.create_index("created_at")
    except Exception:
        pass


# ------------------------------------------------------------------
# CREATE ORGANIZATION
# ------------------------------------------------------------------
@router.post("/create", response_model=OrgResponse, status_code=status.HTTP_201_CREATED)
async def create_organization_endpoint(data: OrgCreateRequest = Body(...)):
    org_name = data.organization_name.strip()
    admin_email = data.email.strip().lower()
    plain_password = data.password

    # Validate
    if await get_organization_by_name(org_name):
        raise HTTPException(status_code=409, detail="Organization already exists")

    collection_name = _slugify_org_name(org_name)
    admin_password_hash = hash_password(plain_password)

    # Create master record
    try:
        created_doc = await create_organization_record(
            org_name,
            collection_name,
            admin_email,
            admin_password_hash,
        )
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Organization already exists")
    except Exception as e:
        print("Error creating organization:", e)
        raise HTTPException(500, "Failed to create organization")

    # Create tenant collections
    db = get_master_db()

    # main tenant collection
    await _ensure_tenant_collection(collection_name)
    await ensure_tenant_indexes(db, collection_name)

    # USERS COLLECTION
    users_coll_name = f"{collection_name}_users"
    users_coll = db[users_coll_name]

    # insert admin user inside tenant user table
    admin_user_doc = {
        "email": admin_email,
        "password_hash": admin_password_hash,
        "role": "admin",
        "created_at": datetime.utcnow()
    }

    try:
        res = await users_coll.insert_one(admin_user_doc)
        admin_tenant_id = res.inserted_id
        # update master admin.admin_id = tenant user id
        await update_organization(org_name, {"admin.admin_id": admin_tenant_id})
    except Exception as e:
        print("Warning: failed to create tenant admin:", e)

    return OrgResponse(
        _id=str(created_doc["_id"]),
        organization_name=org_name,
        collection_name=collection_name,
        created_at=created_doc["created_at"].isoformat(),
    )


# ------------------------------------------------------------------
# GET ORGANIZATION
# ------------------------------------------------------------------
@router.get("/get", response_model=OrgResponse)
async def get_organization(org_name: str = Query(..., alias="organization_name")):
    doc = await get_organization_by_name(org_name)
    if not doc:
        raise HTTPException(404, "Organization not found")

    return OrgResponse(
        _id=str(doc["_id"]),
        organization_name=doc["organization_name"],
        collection_name=doc["collection_name"],
        created_at=doc["created_at"].isoformat() if doc.get("created_at") else None,
    )


# ------------------------------------------------------------------
# UPDATE / MIGRATE ORG NAME + COLLECTION
# ------------------------------------------------------------------
@router.put("/update", response_model=OrgResponse)
async def update_org(
    data: OrgUpdateRequest,
    admin=Depends(get_current_admin),
):
    org_name = admin["org_name"]
    org_doc = await get_organization_by_name(org_name)
    if not org_doc:
        raise HTTPException(status_code=404, detail="Organization not found")

    update_data = {}
    drop_old = bool(data.drop_old_collection)

    db = get_master_db()
    old_collection = org_doc["collection_name"]

    # RENAME CASE
    if data.new_organization_name:
        new_org_name = data.new_organization_name.strip()

        if new_org_name != org_name:
            if await get_organization_by_name(new_org_name):
                raise HTTPException(400, "Organization name already exists")

            new_collection = _slugify_org_name(new_org_name)

            await _ensure_tenant_collection(new_collection)
            await ensure_tenant_indexes(db, new_collection)

            # try fast migrate
            copied = 0
            try:
                copied = await aggregate_out_collection(db, old_collection, new_collection)
            except Exception as e1:
                try:
                    copied = await copy_collection_in_batches(
                        db, old_collection, new_collection, batch_size=1000
                    )
                except Exception as e2:
                    raise HTTPException(
                        500,
                        detail=f"Migration failed: server={e1}, fallback={e2}",
                    )

            # update master
            try:
                await update_organization(
                    org_name,
                    {"organization_name": new_org_name, "collection_name": new_collection},
                )
            except Exception as e:
                # rollback
                try:
                    if new_collection in await db.list_collection_names():
                        await db.drop_collection(new_collection)
                except: pass

                raise HTTPException(500, f"Master update failed: {e}")

            # drop old tenant collection if chosen
            if drop_old:
                try:
                    if old_collection in await db.list_collection_names():
                        await db.drop_collection(old_collection)
                except Exception as e:
                    print("Warning: unable to drop old collection", e)

            updated = await get_organization_by_name(new_org_name)
            return OrgResponse(
                _id=str(updated["_id"]),
                organization_name=updated["organization_name"],
                collection_name=updated["collection_name"],
                created_at=updated["created_at"].isoformat(),
            )

        else:
            update_data["organization_name"] = new_org_name

    # UPDATE ONLY CONNECTION DETAILS
    if data.connection_details is not None:
        update_data["connection_details"] = data.connection_details

    if not update_data:
        raise HTTPException(400, "No update fields provided")

    updated_doc = await update_organization(org_name, update_data)

    return OrgResponse(
        _id=str(updated_doc["_id"]),
        organization_name=updated_doc["organization_name"],
        collection_name=updated_doc["collection_name"],
        created_at=updated_doc["created_at"].isoformat(),
    )


# ------------------------------------------------------------------
# DELETE ORGANIZATION
# ------------------------------------------------------------------
@router.delete("/delete")
async def delete_org(admin=Depends(get_current_admin)):
    org_name = admin["org_name"]

    org_doc = await get_organization_by_name(org_name)
    if not org_doc:
        raise HTTPException(404, "Organization not found")

    tenant_coll = org_doc["collection_name"]
    users_coll = f"{tenant_coll}_users"

    db = get_master_db()

    try:
        if tenant_coll in await db.list_collection_names():
            await db.drop_collection(tenant_coll)
        if users_coll in await db.list_collection_names():
            await db.drop_collection(users_coll)
    except Exception as e:
        print("Warning: failed dropping tenant data:", e)

    deleted = await delete_organization_by_name(org_name)
    if not deleted:
        raise HTTPException(500, "Failed to delete organization")

    return {"detail": "Organization deleted", "organization": org_name}
