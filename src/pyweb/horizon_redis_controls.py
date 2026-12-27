"""Opt-in Redis queue controls.

Mount with a trusted authentication dependency (including CSRF protection
if using cookies) and an explicit per-queue, per-action policy. These
operations are not replay-protected; use appropriate operator controls.
"""
from fastapi import APIRouter,Depends,HTTPException,Response,Path
from pydantic import BaseModel,ConfigDict,Field
from .horizon_redis_reports import _registry,HEADERS
from .orm_tools import sync_call


class Confirmation(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    confirmed:bool


class Retry(Confirmation):
    delay:int=Field(default=0,ge=0,le=365*86400)


class Recovery(Confirmation):
    limit:int=Field(default=100,ge=1,le=1000)


class Purge(Recovery):
    older_than:int=Field(default=86400,ge=0,le=365*86400)


def redis_controls_router(queues,current_user,authorize,*,max_recovery=1000,max_purge=1000,max_retry_delay=365*86400,min_retention=0):
    for value,low,high in ((max_recovery,1,1000),(max_purge,1,1000),(max_retry_delay,0,365*86400),(min_retention,0,365*86400)):
        if type(value) is not int or not low<=value<=high:raise ValueError('Invalid control policy')
    registry=_registry(queues)
    if not callable(current_user) or not callable(authorize):raise TypeError("Authorization required")
    router=APIRouter(prefix="/horizon/redis")
    def execute(name,user,action,identity,data,response,callback):
        response.headers.update(HEADERS)
        try:
            if data.confirmed is not True:raise PermissionError("Confirmation required")
            if user is None or name not in registry or sync_call(authorize,user,action,name,identity) is not True:
                raise PermissionError("Control denied")
            if action=='recover' and data.limit>max_recovery or action=='purge' and (data.limit>max_purge or data.older_than<min_retention) or action=='retry' and data.delay>max_retry_delay:
                raise ValueError('Control exceeds configured policy')
            result=callback(registry[name])
            return result
        except ValueError:raise HTTPException(422,'Invalid control options',headers=HEADERS) from None
        except PermissionError:raise HTTPException(403,"Control denied",headers=HEADERS) from None
        except Exception:raise HTTPException(503,"Redis control outcome uncertain",headers=HEADERS) from None

    def change(name,user,action,identity,data,response,callback):
        def checked(q):
            result=callback(q)
            if type(result) is not bool:raise RuntimeError("Invalid job outcome")
            return result
        changed=execute(name,user,action,identity,data,response,checked)
        if not changed:raise HTTPException(409,"Job state unavailable",headers=HEADERS)
        return {"id":identity,"changed":True}

    def count(name,user,action,data,response,callback):
        def checked(q):
            result=callback(q)
            if type(result) is not int or not 0<=result<=data.limit:
                raise RuntimeError("Invalid control outcome")
            return result
        return execute(name,user,action,None,data,response,checked)

    @router.post("/{name}/jobs/{identity}/cancel")
    def cancel(data:Confirmation,response:Response,name:str=Path(max_length=100),
               identity:str=Path(pattern=r"^[a-f0-9]{32}$"),user=Depends(current_user)):
        return change(name,user,"cancel",identity,data,response,lambda q:q.cancel(identity))

    @router.post("/{name}/jobs/{identity}/retry")
    def retry(data:Retry,response:Response,name:str=Path(max_length=100),
              identity:str=Path(pattern=r"^[a-f0-9]{32}$"),user=Depends(current_user)):
        return change(name,user,"retry",identity,data,response,lambda q:q.retry(identity,confirmed=True,delay=data.delay))

    @router.post("/{name}/recover")
    def recover(data:Recovery,response:Response,name:str=Path(max_length=100),user=Depends(current_user)):
        return {"recovered":count(name,user,"recover",data,response,lambda q:q.recover(limit=data.limit))}

    @router.post("/{name}/purge")
    def purge(data:Purge,response:Response,name:str=Path(max_length=100),user=Depends(current_user)):
        return {"purged":count(name,user,"purge",data,response,
                lambda q:q.purge(older_than=data.older_than,limit=data.limit,confirmed=True))}
    return router
