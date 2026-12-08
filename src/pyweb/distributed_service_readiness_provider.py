from fastapi import APIRouter
from starlette.responses import JSONResponse
from .core import ServiceProvider

class ReadinessProvider(ServiceProvider):
    def __init__(self,checks,*,path="/ready/dependencies"):
        self.checks=dict(checks)
        if not self.checks or len(self.checks)>32 or any(not isinstance(k,str) or not k.isidentifier() or not callable(v) for k,v in self.checks.items()):raise ValueError("Invalid readiness checks")
        self.path=path
    def boot(self,app):
        router=APIRouter()
        @router.get(self.path,include_in_schema=False)
        def ready():
            status=[]
            for check in self.checks.values():
                try:status.append(check() is True)
                except Exception:status.append(False)
            ok=all(status)
            return JSONResponse({"ready":ok},status_code=200 if ok else 503,headers={"Cache-Control":"no-store"})
        app.include_router(router)
