"""Explicit disposal for server-owned LiveComponents state."""
import time
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,ConfigDict,Field
from sqlalchemy import delete,select
from .live_components import Instance,IDENT,SAFE,fail

class ReleaseInput(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    version:int=Field(ge=0,lt=2**53)

def release(components,user,name,identity,version):
    if not isinstance(identity,str) or not IDENT.fullmatch(identity): raise fail(404,"Unknown instance")
    if type(version) is not int or not 0<=version<2**53: raise fail(422,"Invalid version")
    components._definition(user,name,"unmount")
    owner=components._owner(user)
    where=(Instance.id==identity,Instance.owner==owner,Instance.component==name,Instance.expires>int(time.time()))
    with components.db.transaction() as session:
        if session.execute(delete(Instance).where(*where,Instance.version==version)).rowcount==1:
            return True
        if session.scalar(select(Instance.id).where(*where)) is not None: raise fail(409,"Stale component version")
        raise fail(404,"Unknown instance")

def release_router(components,current_user):
    router=APIRouter(prefix="/live-components")
    @router.post("/{name}/{identity}/unmount",status_code=204)
    def unmount(name:str,identity:str,data:ReleaseInput,user=Depends(current_user)):
        release(components,user,name,identity,data.version)
        from starlette.responses import Response
        return Response(status_code=204,headers=SAFE)
    return router
