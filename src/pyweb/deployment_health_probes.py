import inspect
import re
from fastapi import APIRouter
from starlette.responses import JSONResponse
from sqlalchemy import text

def health_router(db,checks=None,*,expose_checks=True):
    if type(expose_checks) is not bool:
        raise ValueError("Invalid health detail policy")
    checks=dict(checks or {})
    if len(checks)>20 or "database" in checks or any(
        not isinstance(k,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}",k)
        or not callable(v) or inspect.iscoroutinefunction(v) for k,v in checks.items()
    ):
        raise ValueError("Invalid health checks")
    def database():
        with db.transaction() as session:
            return session.execute(text("SELECT 1")).scalar()==1
    checks={"database":database,**checks}
    router=APIRouter()
    @router.get("/health/live",include_in_schema=False)
    def live(): return JSONResponse({"status":"ok"},headers={"Cache-Control":"no-store"})
    @router.get("/health/ready",include_in_schema=False)
    def ready():
        results={}
        for name,check in checks.items():
            try:
                value=check()
                if inspect.iscoroutine(value):value.close()
                results[name]="ok" if value is True else "unavailable"
            except Exception: results[name]="unavailable"
        ok=all(value=="ok" for value in results.values())
        body={"status":"ok" if ok else "unavailable"}
        if expose_checks:body["checks"]=results
        return JSONResponse(body,status_code=200 if ok else 503,headers={"Cache-Control":"no-store"})
    return router
