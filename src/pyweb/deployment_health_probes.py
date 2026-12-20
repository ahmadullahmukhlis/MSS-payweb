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

def validate_health_path(path):
    if path not in ("/health/live","/health/ready"):raise ValueError("Unknown health endpoint")
    return path

def validate_health_body(body,*,detailed=False):
    if type(detailed) is not bool or not isinstance(body,dict) or body.get("status") not in ("ok","unavailable"):raise ValueError("Invalid health body")
    if set(body)!=( {"status","checks"} if detailed else {"status"}):raise ValueError("Unexpected health fields")
    if detailed:
        checks=body["checks"]
        if not isinstance(checks,dict) or not 1<=len(checks)<=21 or any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}",k) or v not in ("ok","unavailable") for k,v in checks.items()):raise ValueError("Invalid check details")
        if (body["status"]=="ok")!=all(v=="ok" for v in checks.values()):raise ValueError("Inconsistent status")
    return body

def expected_health_status(body,*,detailed=False):
    return 200 if validate_health_body(body,detailed=detailed)["status"]=="ok" else 503

def validate_health_headers(headers):
    if headers.get("cache-control","").strip().lower()!="no-store" or headers.get("content-type","").split(";")[0].strip().lower()!="application/json":raise ValueError("Invalid health response headers")
    return True

def inspect_health_response(response,*,detailed=False):
    import json
    validate_health_headers(response.headers)
    raw=response.content
    if len(raw)>16384:raise ValueError("Health response exceeds budget")
    body=validate_health_body(json.loads(raw),detailed=detailed)
    if response.status_code!=expected_health_status(body,detailed=detailed):raise ValueError("Inconsistent health response")
    return body

def check_endpoint(client,path,*,detailed=False):
    path=validate_health_path(path)
    if path=="/health/live" and detailed:raise ValueError("Liveness must not expose details")
    return inspect_health_response(client.get(path,follow_redirects=False),detailed=detailed)

def health_pair(client,*,detailed=False):
    live=check_endpoint(client,"/health/live")
    ready=check_endpoint(client,"/health/ready",detailed=detailed)
    return {"live":live["status"]=="ok","ready":ready["status"]=="ok"}

def require_healthy(client,*,detailed=False):
    report=health_pair(client,detailed=detailed)
    if not all(report.values()):raise RuntimeError("Application not ready")
    return report

def failed_checks(body):
    body=validate_health_body(body,detailed=True)
    return tuple(sorted(k for k,v in body["checks"].items() if v=="unavailable"))

def health_regression(previous,current):
    a,b=map(lambda r:validate_health_body(r,detailed=True),(previous,current))
    return {"new_failures":tuple(sorted(set(failed_checks(b))-set(failed_checks(a)))),"recovered":tuple(sorted(set(failed_checks(a))-set(failed_checks(b)))),"changed_inventory":tuple(sorted(a["checks"].keys()^b["checks"].keys()))}
