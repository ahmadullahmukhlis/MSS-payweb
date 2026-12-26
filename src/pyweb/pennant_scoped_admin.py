"""Private operator API for an explicitly configured Pennant namespace."""
import re
from fastapi import APIRouter,Depends,HTTPException,Request
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse
from .pennant_scoped_features import ScopedFeatures
from .http_json_body_strict import strict_json_fields

_HEADERS={"Cache-Control":"private, no-store"}

def _error(status,message):return HTTPException(status,message,headers=_HEADERS)

def _reply(payload,status=200):return JSONResponse(payload,status_code=status,headers=_HEADERS)

def _fields(value):
    if not isinstance(value,list) or not 1<=len(value)<=100 or any(not isinstance(n,str) or not 1<=len(n)<=100 for n in value) or len(set(value))!=len(value):
        raise _error(422,"Invalid feature selection")
    return value

async def _body(request,fields):
    try:
        return await strict_json_fields(request,required=fields,allowed=fields,max_bytes=32768,max_depth=8,max_nodes=1000)
    except HTTPException as exc:
        raise _error(exc.status_code,exc.detail) from None

def scoped_admin_router(features,current_user,authorize,*,prefix="/features/scoped-admin"):
    """Namespace is pinned by application configuration, never by request input.

    Read and mutation permissions are evaluated by ScopedFeatures for each
    selected feature. Assignment state is not the effective rollout decision.
    """
    if not isinstance(features,ScopedFeatures) or not callable(current_user) or not callable(authorize):
        raise TypeError("Explicit feature policies required")
    if not isinstance(prefix,str) or not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)+",prefix):
        raise ValueError("Invalid route prefix")
    router=APIRouter(prefix=prefix)

    def principal(actor):
        if actor is None:raise _error(401,"Authentication required")
        return {"actor":actor,"authorize":authorize}

    async def invoke(fn,*args,**kwargs):
        try:return await run_in_threadpool(fn,*args,**kwargs)
        except PermissionError:raise _error(403,"Assignment access denied") from None
        except (ValueError,TypeError):raise _error(422,"Invalid assignment") from None

    @router.post("/inspect")
    async def inspect(request:Request,actor=Depends(current_user)):
        policy=principal(actor)
        data=await _body(request,("feature","subject"))
        state=await invoke(features.inspect,data["feature"],data["subject"],**policy)
        return _reply({"namespace":features.namespace,"assignment":state})

    @router.post("/inventory")
    async def inventory(request:Request,actor=Depends(current_user)):
        policy=principal(actor)
        data=await _body(request,("subject","names"))
        names=_fields(data["names"])
        result=await invoke(features.inventory,data["subject"],names=names,**policy)
        return _reply({"namespace":features.namespace,"assignments":result})

    @router.post("/compare")
    async def compare(request:Request,actor=Depends(current_user)):
        policy=principal(actor)
        data=await _body(request,("feature","subject","expected","replacement"))
        changed=await invoke(features.compare,data["feature"],data["subject"],
                             expected=data["expected"],replacement=data["replacement"],**policy)
        if changed is not True:raise _error(409,"Assignment state changed")
        return _reply({"changed":True,"namespace":features.namespace})

    @router.post("/compare-batch")
    async def compare_batch(request:Request,actor=Depends(current_user)):
        policy=principal(actor)
        data=await _body(request,("changes",))
        changes=data["changes"]
        if not isinstance(changes,list) or not 1<=len(changes)<=100:
            raise _error(422,"Invalid assignment batch")
        changed=await invoke(features.compare_many,changes,**policy)
        if changed is not True:raise _error(409,"Assignment batch conflicted")
        return _reply({"changed":len(changes),"namespace":features.namespace})

    @router.post("/subject-inventory")
    async def subject_inventory(request:Request,actor=Depends(current_user)):
        policy=principal(actor)
        data=await _body(request,("subjects","names"))
        rows=await invoke(features.subject_inventory,data["subjects"],names=_fields(data["names"]),**policy)
        return _reply({"namespace":features.namespace,"assignments":rows})

    @router.post("/assignment-summary")
    async def assignment_summary(request:Request,actor=Depends(current_user)):
        policy=principal(actor)
        data=await _body(request,("subjects","names"))
        rows=await invoke(features.assignment_summary,data["subjects"],names=_fields(data["names"]),**policy)
        return _reply({"namespace":features.namespace,"summary":rows})

    @router.post("/reset")
    async def reset(request:Request,actor=Depends(current_user)):
        policy=principal(actor)
        data=await _body(request,("subject","names"))
        count=await invoke(features.reset,data["subject"],names=_fields(data["names"]),**policy)
        return _reply({"namespace":features.namespace,"removed":count})
    return router
