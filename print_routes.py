# print_routes.py (place in project root and run with your venv)
from app.main import app

for r in app.router.routes:
    try:
        methods = r.methods if hasattr(r, "methods") else None
        print(f"{getattr(r,'name',r)} -> path: {r.path} methods: {methods}")
    except Exception:
        print("route:", r)
