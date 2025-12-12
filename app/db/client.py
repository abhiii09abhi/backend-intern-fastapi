# app/db/client.py
import asyncio
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from pymongo import ASCENDING
from pymongo.errors import DuplicateKeyError

from app.config import settings

# single global client for the app
_client: Optional[AsyncIOMotorClient] = None


def get_client() -> AsyncIOMotorClient:
    """
    Return (and lazily create) the global Motor client.
    """
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(settings.MONGO_URI)
    return _client


def close_client() -> None:
    """
    Close the global motor client (useful for cleanup/tests).
    """
    global _client
    if _client is not None:
        _client.close()
        _client = None


def get_master_db() -> AsyncIOMotorDatabase:
    """
    Returns the master database instance (Motor DB object).
    Example usage: db = get_master_db(); await db[collection].find_one(...)
    """
    client = get_client()
    return client[settings.MASTER_DB_NAME]


def get_db(db_name: str) -> AsyncIOMotorDatabase:
    """
    Convenience: get any database by name.
    """
    client = get_client()
    return client[db_name]


def get_collection(db: AsyncIOMotorDatabase, collection_name: str) -> AsyncIOMotorCollection:
    """
    Convenience: return a collection handle for given DB and name.
    """
    return db[collection_name]


async def init_master_indexes() -> None:
    """
    Ensure indexes required by the master database.
    Currently ensures a unique index on organization_name in the master collection.
    Safe to call multiple times.
    """
    db = get_master_db()
    coll = db[settings.MASTER_COLLECTION_NAME]
    try:
        await coll.create_index(
            [("organization_name", ASCENDING)], unique=True, name="uq_org_name"
        )
    except Exception as e:
        # index creation might fail if Mongo not reachable; log or re-raise as needed
        print("Warning: could not ensure master indexes:", e)


async def ensure_tenant_indexes(db: AsyncIOMotorDatabase, collection_name: str) -> None:
    """
    Create recommended indexes for a tenant collection:
      - text index on `title` (for simple full-text search)
      - index on `category` (fast filtering)
      - index on `created_at` (fast sorting / range queries)

    This is best-effort and safe to call multiple times.
    """
    try:
        coll = db[collection_name]
        # text index on title
        # Motor / PyMongo accept either ("title", "text") or [("title", "text")]
        await coll.create_index([("title", "text")], default_language="english", name="ix_title_text")
        # category index
        await coll.create_index([("category", ASCENDING)], name="ix_category")
        # created_at index
        await coll.create_index([("created_at", ASCENDING)], name="ix_created_at")
    except Exception as e:
        # Non-fatal: log and continue. In production you might send this to logging.
        print(f"Warning: could not create tenant indexes for '{collection_name}': {e}")

# Add these functions to app/db/client.py (below existing functions)

async def aggregate_out_collection(db, src_collection: str, dst_collection: str) -> int:
    """
    Try server-side copy using aggregation $out. Returns number of docs in destination after copy.
    Note: $out requires proper server version & permissions.
    """
    try:
        # run aggregate with $out
        pipeline = [{"$match": {}}, {"$out": dst_collection}]
        # Using to_list(1) just to execute pipeline; the $out writes server-side.
        await db[src_collection].aggregate(pipeline).to_list(length=1)
        # Count documents copied
        count = await db[dst_collection].count_documents({})
        return count
    except Exception as e:
        # propagate the exception to allow fallback to app-side copy
        raise


async def copy_collection_in_batches(db, src_collection: str, dst_collection: str, batch_size: int = 1000) -> int:
    """
    Application-side batched copy:
      - iterates documents from src (streaming)
      - removes _id before inserting to let Mongo create new _id
      - inserts in batches to dst
    Returns number of documents copied.
    """
    src = db[src_collection]
    dst = db[dst_collection]
    copied = 0
    cursor = src.find({}, batch_size=batch_size)
    batch = []
    async for doc in cursor:
        # remove _id so Mongo will generate a new one
        doc.pop("_id", None)
        batch.append(doc)
        if len(batch) >= batch_size:
            await dst.insert_many(batch)
            copied += len(batch)
            batch = []
    # insert remainder
    if batch:
        await dst.insert_many(batch)
        copied += len(batch)
    return copied
