# app/db/master_repo.py
from typing import Optional
from datetime import datetime
from bson.objectid import ObjectId

from app.db.client import get_master_db
from app.config import settings

MASTER_COLL = settings.MASTER_COLLECTION_NAME


async def create_organization_record(
    organization_name: str,
    collection_name: str,
    admin_email: str,
    admin_password_hash: str,
) -> dict:
    db = get_master_db()
    coll = db[MASTER_COLL]
    admin_id = ObjectId()
    doc = {
        "organization_name": organization_name,
        "collection_name": collection_name,
        "admin": {
            "email": admin_email,
            "password_hash": admin_password_hash,
            "admin_id": admin_id,
        },
        "connection_details": None,
        "created_at": datetime.utcnow(),
    }
    result = await coll.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc


async def get_organization_by_name(organization_name: str) -> Optional[dict]:
    db = get_master_db()
    coll = db[MASTER_COLL]
    return await coll.find_one({"organization_name": organization_name})


async def get_organization_by_admin_email(email: str) -> Optional[dict]:
    db = get_master_db()
    coll = db[MASTER_COLL]
    return await coll.find_one({"admin.email": email})


async def update_organization(organization_name: str, update_data: dict) -> Optional[dict]:
    db = get_master_db()
    coll = db[MASTER_COLL]
    # Use return_document via pymongo ReturnDocument if needed — motor accepts same arg
    res = await coll.find_one_and_update(
        {"organization_name": organization_name},
        {"$set": update_data},
        return_document=True
    )
    return res


async def delete_organization_by_name(organization_name: str) -> Optional[dict]:
    db = get_master_db()
    coll = db[MASTER_COLL]
    deleted = await coll.find_one_and_delete({"organization_name": organization_name})
    return deleted
