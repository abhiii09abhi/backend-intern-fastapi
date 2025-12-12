# app/routers/tenant_router.py
from fastapi import APIRouter, Depends, HTTPException, status, Query
from bson import ObjectId
from typing import Optional, List, Any, Dict

from app.dependencies import get_current_user, require_role
from app.db.client import get_master_db, ensure_tenant_indexes
from app.models.tenant_models import TenantItemCreate, TenantItemUpdate, TenantItemsQueryParams

router = APIRouter(prefix="/tenant", tags=["Tenant Data"])


def _get_collection_for_user(user_info: dict):
    org_doc = user_info["org_doc"]
    db = get_master_db()
    return db[org_doc["collection_name"]]


@router.post("/create", status_code=status.HTTP_201_CREATED)
async def create_item(payload: TenantItemCreate, user=Depends(get_current_user)):
    coll = _get_collection_for_user(user)
    doc = payload.dict()
    # add created_at for sorting
    from datetime import datetime
    doc["created_at"] = datetime.utcnow()
    res = await coll.insert_one(doc)
    # ensure indexes once per collection (best-effort)
    try:
        await ensure_tenant_indexes(coll.database, coll.name)
    except Exception:
        pass
    return {"message": "Item created", "id": str(res.inserted_id)}


@router.get("/items")
async def get_items(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=500),
    sort_by: Optional[str] = Query("created_at"),
    sort_dir: Optional[str] = Query("desc", regex="^(asc|desc)$"),
    filter_field: Optional[str] = Query(None),
    filter_value: Optional[str] = Query(None),
    q: Optional[str] = Query(None, description="full text search"),
    user=Depends(get_current_user),
):
    """
    Paginated, filterable, sortable list.
    - page, size: pagination
    - sort_by, sort_dir: sort field & direction
    - filter_field & filter_value: exact match filter (e.g., category=Electronics)
    - q: simple full-text search on text index (title)
    """
    coll = _get_collection_for_user(user)

    # Build filter
    mongo_filter: Dict[str, Any] = {}
    if filter_field and filter_value is not None:
        # try to cast numeric values if possible
        val = filter_value
        # naive cast attempts
        try:
            if "." in filter_value:
                val = float(filter_value)
            else:
                val = int(filter_value)
        except Exception:
            val = filter_value
        mongo_filter[filter_field] = val

    # text search
    if q:
        mongo_filter["$text"] = {"$search": q}

    # sorting
    sort_dir_value = -1 if sort_dir == "desc" else 1
    sort_spec = [(sort_by, sort_dir_value)]

    skip = (page - 1) * size
    cursor = coll.find(mongo_filter).sort(sort_spec).skip(skip).limit(size)
    items = await cursor.to_list(length=size)

    # total count for pagination
    total = await coll.count_documents(mongo_filter)

    # convert ObjectId to string
    for it in items:
        it["_id"] = str(it["_id"])

    return {
        "page": page,
        "size": size,
        "total": total,
        "items": items,
    }


@router.put("/update/{item_id}", response_model=dict)
async def update_item(item_id: str, payload: TenantItemUpdate, user=Depends(get_current_user)):
    coll = _get_collection_for_user(user)
    try:
        oid = ObjectId(item_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid ObjectId")
    update_doc = {k: v for k, v in payload.dict().items() if v is not None}
    if not update_doc:
        raise HTTPException(status_code=400, detail="No fields to update")
    updated = await coll.find_one_and_update({"_id": oid}, {"$set": update_doc}, return_document=True)
    if not updated:
        raise HTTPException(status_code=404, detail="Item not found")
    updated["_id"] = str(updated["_id"])
    return updated


@router.delete("/delete/{item_id}")
async def delete_item(item_id: str, user=Depends(get_current_user)):
    coll = _get_collection_for_user(user)
    try:
        oid = ObjectId(item_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid ObjectId")
    deleted = await coll.find_one_and_delete({"_id": oid})
    if not deleted:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"message": "Item deleted", "id": item_id}
