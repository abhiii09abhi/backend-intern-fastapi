# app/main.py
from fastapi import FastAPI
from app.db.client import init_master_indexes, get_client
from app.config import settings

from app.routers.tenant_router import router as tenant_router
# tenant_user_router was removed intentionally to avoid duplicate user logic
from app.routers.org_router import router as org_router
from app.routers.admin_router import router as admin_router
from app.routers.user_router import router as user_router

app = FastAPI(title="Multi-tenant Org Management")

# include routers (order not critical)
app.include_router(user_router)
app.include_router(org_router)
app.include_router(admin_router)
app.include_router(tenant_router)

@app.on_event("startup")
async def startup_event():
    try:
        _ = get_client()
        await init_master_indexes()
        print("Connected to MongoDB and ensured master indexes.")
    except Exception as e:
        # prefer logging in production; prints ok for local dev
        print("Warning: startup DB init failed:", e)

@app.get("/")
async def home():
    return {"message": "FastAPI + MongoDB setup (step 4) OK"}
