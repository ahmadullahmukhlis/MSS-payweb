"""Read-only Scout management status for one server-configured index."""
from fastapi import APIRouter,Depends,HTTPException,Response
from .scout import MeiliEngine
from .scout_health import index_health

def status_router(engine,current_user,authorize):
    if not isinstance(engine,MeiliEngine) or not callable(current_user) or not callable(authorize):
        raise TypeError("Trusted engine and policies required")
    router=APIRouter(prefix="/search/admin")
    headers={"Cache-Control":"private, no-store"}
    @router.get("/health")
    def health(response:Response,user=Depends(current_user)):
        response.headers.update(headers)
        try:return index_health(engine,user,lambda u,i:authorize(u,"health",i,None))
        except PermissionError:raise HTTPException(403,"Access denied",headers=headers) from None
        except ValueError:raise HTTPException(502,"Invalid provider response",headers=headers) from None
    @router.get("/tasks/{uid}")
    def task(uid:int,response:Response,user=Depends(current_user)):
        response.headers.update(headers)
        if not 0<=uid<2**63:raise HTTPException(422,"Invalid task",headers=headers)
        if user is None or authorize(user,"task",engine.index,uid) is not True:
            raise HTTPException(403,"Access denied",headers=headers)
        try:state=engine.task(uid)
        except PermissionError:raise HTTPException(403,"Access denied",headers=headers) from None
        except ValueError:raise HTTPException(502,"Invalid provider response",headers=headers) from None
        if state not in ("enqueued","processing","succeeded","failed","canceled"):
            raise HTTPException(502,"Invalid provider response",headers=headers)
        return {"task":uid,"status":state}
    return router
