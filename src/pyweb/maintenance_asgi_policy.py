"""An explicit maintenance gate for standalone ASGI applications."""
import re
from collections.abc import Mapping
from starlette.responses import JSONResponse,Response

def maintenance_exempt_path(value):
    if not isinstance(value,str) or not 1<=len(value)<=512 or not re.fullmatch(r"/[A-Za-z0-9_./-]*",value) or "//" in value or any(p in (".","..") for p in value.split("/")):
        raise ValueError("Invalid exempt path")
    return value

def maintenance_exemptions(paths):
    if not isinstance(paths,(tuple,list)) or len(paths)>32:raise ValueError("Invalid exemptions")
    rows=tuple(maintenance_exempt_path(p) for p in paths)
    if len(set(rows))!=len(rows):raise ValueError("Duplicate exemption")
    return frozenset(rows)

def maintenance_validate_state(state):
    if not isinstance(state,Mapping) or type(state.get("active")) is not bool:raise ValueError("Invalid maintenance state")
    if state["active"]:
        retry=state.get("retry_after")
        if type(retry) is not int or not 1<=retry<=86400:raise ValueError("Invalid retry time")
        return {"active":True,"retry_after":retry}
    return {"active":False}

def maintenance_scope_exempt(scope,paths):
    if scope.get("type")!="http" or scope.get("method") not in ("GET","HEAD"):return False
    path=scope.get("path")
    if not isinstance(path,str) or path not in paths:return False
    raw=scope.get("raw_path")
    return raw is None or raw==path.encode("ascii")

def maintenance_state(maintenance):
    try:return maintenance_validate_state(maintenance.status())
    except (ValueError,TypeError,OSError):return {"active":True,"retry_after":60}

def maintenance_response_headers(state):
    state=maintenance_validate_state(state)
    result={"Cache-Control":"no-store"}
    if state["active"]:result["Retry-After"]=str(state["retry_after"])
    return result

def maintenance_unavailable(state,method):
    state=maintenance_validate_state(state)
    if not state["active"]:raise ValueError("Service is available")
    headers=maintenance_response_headers(state)
    if method=="HEAD":return Response(status_code=503,headers=headers)
    return JSONResponse({"message":"Service unavailable"},status_code=503,headers=headers)

def maintenance_readiness(maintenance,method="GET"):
    if method not in ("GET","HEAD"):raise ValueError("Invalid readiness method")
    state=maintenance_state(maintenance)
    return Response(status_code=503 if state["active"] else 200,headers=maintenance_response_headers(state))

class MaintenanceGate:
    def __init__(self,app,maintenance,*,exempt=()):
        if not callable(app) or not callable(getattr(maintenance,"status",None)):raise TypeError("Application and maintenance provider required")
        self.app,self.maintenance,self.exempt=app,maintenance,maintenance_exemptions(exempt)
    async def __call__(self,scope,receive,send):
        kind=scope.get("type")
        if kind not in ("http","websocket") or maintenance_scope_exempt(scope,self.exempt):
            await self.app(scope,receive,send);return
        from starlette.concurrency import run_in_threadpool
        state=await run_in_threadpool(maintenance_state,self.maintenance)
        if not state["active"]:
            await self.app(scope,receive,send);return
        if kind=="websocket":
            await send({"type":"websocket.close","code":1013});return
        await maintenance_unavailable(state,scope.get("method"))(scope,receive,send)

def maintenance_readiness_router(maintenance,*,path="/ready"):
    from fastapi import APIRouter,Request
    path=maintenance_exempt_path(path)
    router=APIRouter()
    @router.api_route(path,methods=["GET","HEAD"],include_in_schema=False)
    def ready(request:Request):return maintenance_readiness(maintenance,request.method)
    return router
