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

def validate_checks(checks):
    if not isinstance(checks,dict) or not 1<=len(checks)<=32 or any(not isinstance(k,str) or not k.isidentifier() or not callable(v) for k,v in checks.items()):raise ValueError("Invalid readiness checks")
    return dict(checks)

def evaluate_check(check,*,clock=None):
    import time
    clock=time.monotonic if clock is None else clock
    start=clock()
    try:ready=check() is True
    except Exception:ready=False
    return {"ready":ready,"seconds":max(0,clock()-start)}

def evaluate_checks(checks):
    return {name:evaluate_check(check) for name,check in validate_checks(checks).items()}

def failed_checks(results):
    return tuple(sorted(name for name,row in results.items() if row.get("ready") is not True))

def readiness_report(results):
    failed=failed_checks(results)
    return {"ready":bool(results) and not failed,"total":len(results),"failed":failed,"checks":results}

def require_ready(results):
    report=readiness_report(results)
    if not report["ready"]:raise RuntimeError("Service readiness failed")
    return report

def select_checks(checks,names):
    checks=validate_checks(checks)
    if not isinstance(names,(list,tuple)) or not names or len(set(names))!=len(names) or not set(names)<=checks.keys():raise ValueError("Invalid check selection")
    return {name:checks[name] for name in names}

def merge_checks(*groups):
    result={}
    for group in groups:
        group=validate_checks(group)
        if result.keys()&group.keys():raise ValueError("Duplicate readiness check")
        result.update(group)
    return validate_checks(result)

def public_readiness_response(checks):
    report=readiness_report(evaluate_checks(checks));ok=report["ready"]
    return JSONResponse({"ready":ok},status_code=200 if ok else 503,headers={"Cache-Control":"no-store"})

class DiagnosticReadinessProvider(ReadinessProvider):
    def report(self):
        return readiness_report(evaluate_checks(self.checks))
    def boot(self,app):
        router=APIRouter()
        @router.get(self.path,include_in_schema=False)
        def ready():return public_readiness_response(self.checks)
        app.include_router(router)

