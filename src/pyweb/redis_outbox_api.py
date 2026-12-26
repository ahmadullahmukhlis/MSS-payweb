"""Operator API for private Redis outbox management.

Mount with trusted authentication, explicit queue-level policies, and CSRF
protection for cookie authentication. Drain may partially succeed across stores.
"""
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from pydantic import BaseModel,ConfigDict,Field
from .redis_queue_outbox import RedisOutbox
from .redis_outbox_maintenance import CleanupEntry,outbox_inventory,outbox_counts,review_cleanup,apply_cleanup
from .redis_job_queue import _label,_identity
from .orm_tools import sync_call

HEADERS={"Cache-Control":"private, no-store"}

class Strict(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)

class Drain(Strict):
    confirmed:bool
    limit:int=Field(default=100,ge=1,le=100)

class CleanupRow(Strict):
    id:str=Field(pattern=r"^[a-f0-9]{32}$")
    job_id:str=Field(pattern=r"^[a-f0-9]{32}$")

class CleanupPlan(Strict):
    entries:list[CleanupRow]=Field(min_length=1,max_length=100)

class CleanupApply(CleanupPlan):
    confirmed:bool
    digest:str=Field(pattern=r"^[a-f0-9]{64}$")

def outbox_router(outboxes,current_user,authorize):
    if not isinstance(outboxes,dict) or not 1<=len(outboxes)<=100 or not all(
        isinstance(o,RedisOutbox) for o in outboxes.values()):
        raise ValueError("Invalid outbox registry")
    if not callable(current_user) or not callable(authorize):raise TypeError("Trusted policies required")
    registry=dict(outboxes)
    for name in registry:_label(name)
    if len({o.key for o in registry.values()})!=len(registry):raise ValueError("Duplicate outbox scope")
    router=APIRouter(prefix="/horizon/outbox")

    def run(name,user,response,action,fn):
        response.headers.update(HEADERS)
        def permit(actor,operation,identity=None):
            return actor is not None and sync_call(authorize,actor,name,operation,identity) is True
        try:
            if name not in registry or not permit(user,action):raise PermissionError()
            return fn(registry[name],permit)
        except PermissionError:raise HTTPException(403,"Outbox operation denied",headers=HEADERS) from None
        except ValueError:raise HTTPException(422,"Invalid outbox request",headers=HEADERS) from None
        except Exception:raise HTTPException(503,"Outbox unavailable or outcome uncertain",headers=HEADERS) from None

    @router.get("/{name}/counts")
    def counts(name:str,response:Response,user=Depends(current_user)):
        return run(name,user,response,"counts",lambda o,p:outbox_counts(o,user,p))

    @router.get("/{name}/inventory")
    def inventory(name:str,response:Response,delivered:bool=False,after:str=Query("",max_length=32),
                  limit:int=Query(50,ge=1,le=100),user=Depends(current_user)):
        return run(name,user,response,"inventory-delivered" if delivered else "inventory-pending",
                   lambda o,p:outbox_inventory(o,user,p,delivered=delivered,after=after,limit=limit))

    @router.get("/{name}/entries/{identity}")
    def status(name:str,identity:str,response:Response,user=Depends(current_user)):
        def read(o,p):
            _identity(identity)
            if not p(user,"status",identity):raise PermissionError()
            return o.status(identity)
        result=run(name,user,response,"status",read)
        if result is None:raise HTTPException(404,"Entry unavailable",headers=HEADERS)
        return result

    @router.post("/{name}/drain")
    def drain(name:str,data:Drain,response:Response,user=Depends(current_user)):
        return run(name,user,response,"drain",lambda o,p:o.drain(actor=user,
                   authorize=lambda a,i,n:p(a,"dispatch",i),limit=data.limit,confirmed=data.confirmed))

    @router.post("/{name}/cleanup/review")
    def review(name:str,data:CleanupPlan,response:Response,user=Depends(current_user)):
        rows=[CleanupEntry(**r.model_dump()) for r in data.entries]
        return run(name,user,response,"review-cleanup",lambda o,p:review_cleanup(o,user,p,rows))

    @router.post("/{name}/cleanup/apply")
    def apply(name:str,data:CleanupApply,response:Response,user=Depends(current_user)):
        rows=[CleanupEntry(**r.model_dump()) for r in data.entries]
        result=run(name,user,response,"cleanup",lambda o,p:apply_cleanup(o,user,p,rows,
                   digest=data.digest,confirmed=data.confirmed))
        if result["conflict"]:raise HTTPException(409,"Cleanup plan changed",headers=HEADERS)
        return result
    return router
