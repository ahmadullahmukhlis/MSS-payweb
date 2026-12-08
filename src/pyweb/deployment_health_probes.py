from fastapi import APIRouter
from starlette.responses import JSONResponse
from sqlalchemy import text

def health_router(db,checks=None):
    checks=dict(checks or {})
    if len(checks)>20 or "database" in checks or any(not isinstance(k,str) or not k or not callable(v) for k,v in checks.items()): raise ValueError("Invalid health checks")
    def database():
        with db.transaction() as session:
            return session.execute(text("SELECT 1")).scalar()==1
    checks={"database":database,**checks}
    router=APIRouter()
    @router.get("/health/live",include_in_schema=False)
    def live(): return {"status":"ok"}
    @router.get("/health/ready",include_in_schema=False)
    def ready():
        results={}
        for name,check in checks.items():
            try: results[name]="ok" if check() is True else "unavailable"
            except Exception: results[name]="unavailable"
        ok=all(value=="ok" for value in results.values())
        return JSONResponse({"status":"ok" if ok else "unavailable","checks":results},status_code=200 if ok else 503,headers={"Cache-Control":"no-store"})
    return router
