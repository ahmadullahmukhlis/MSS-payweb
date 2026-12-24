"""Explicit disposal for server-owned LiveComponents state."""
import time
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,ConfigDict,Field
from sqlalchemy import delete,select,or_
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

def release_entry(name,identity,version):
    from .live_components import NAME
    if not isinstance(name,str) or not NAME.fullmatch(name) or not isinstance(identity,str) or not IDENT.fullmatch(identity) or type(version) is not int or not 0<=version<2**53:raise ValueError('Invalid release entry')
    return {'name':name,'identity':identity,'version':version}

def release_plan(entries):
    if not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=100 or any(not isinstance(v,dict) or set(v)!={'name','identity','version'} for v in entries):raise ValueError('Invalid release plan')
    rows=tuple(release_entry(**v) for v in entries)
    if len({v['identity'] for v in rows})!=len(rows):raise ValueError('Duplicate instance')
    return tuple(sorted(rows,key=lambda v:v['identity']))

def release_plan_digest(entries):
    import hashlib,json
    return hashlib.sha256(json.dumps(release_plan(entries),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def authorize_release_plan(components,user,entries):
    rows=release_plan(entries)
    if user is None:raise fail(403,'Forbidden component action')
    for name in dict.fromkeys(v['name'] for v in rows):components._definition(user,name,'unmount')
    return components._owner(user),rows

def release_match(owner,entry,now):
    row=release_entry(**entry)
    if not isinstance(owner,str) or not owner or type(now) is not int or now<0:raise ValueError('Invalid release scope')
    return (Instance.id==row['identity'],Instance.owner==owner,Instance.component==row['name'],Instance.expires>now,Instance.version==row['version'])

def _release_identity(row):
    from sqlalchemy import and_
    return and_(Instance.id==row["identity"],Instance.component==row["name"],Instance.version==row["version"])

def release_batch(components,user,entries):
    owner,rows=authorize_release_plan(components,user,entries);now=int(time.time())
    with components.db.transaction() as session:
        criteria=or_(*( _release_identity(row) for row in rows))
        deleted=session.execute(delete(Instance).where(Instance.owner==owner,Instance.expires>now,criteria))
        if deleted.rowcount!=len(rows):
            raise fail(409,'Instance unavailable or stale')
    return {'released':len(rows)}

def release_confirmed_batch(components,user,entries,*,expected):
    import hmac
    rows=release_plan(entries)
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(release_plan_digest(rows),expected):raise ValueError('Release plan changed')
    return release_batch(components,user,rows)

def release_inventory(components,user,entries):
    owner,rows=authorize_release_plan(components,user,entries);now=int(time.time());result=[]
    with components.db.transaction() as session:
        criteria=or_(*(_release_identity(row) for row in rows))
        present=set(session.scalars(select(Instance.id).where(Instance.owner==owner,Instance.expires>now,criteria)))
        result=[{"identity":row["identity"],"ready":row["identity"] in present} for row in rows]
    return tuple(result)

def release_require_ready(components,user,entries):
    rows=release_inventory(components,user,entries)
    if any(not v['ready'] for v in rows):raise fail(409,'Instance unavailable or stale')
    return rows

def release_batch_router(components,current_user):
    class BatchInput(BaseModel):
        model_config=ConfigDict(extra='forbid',strict=True)
        entries:list[dict]=Field(min_length=1,max_length=100)
        digest:str=Field(min_length=64,max_length=64)
    class PreviewInput(BaseModel):
        model_config=ConfigDict(extra='forbid',strict=True)
        entries:list[dict]=Field(min_length=1,max_length=100)
    router=APIRouter(prefix='/live-components')
    @router.post('/unmount-batch/preview')
    def preview(data:PreviewInput,user=Depends(current_user)):
        from starlette.responses import JSONResponse
        try:
            rows=release_plan(data.entries)
            inventory=release_inventory(components,user,rows)
            result={"digest":release_plan_digest(rows),"entries":inventory,
                    "ready":all(row["ready"] for row in inventory)}
        except ValueError:raise fail(422,'Invalid release plan') from None
        return JSONResponse(result,headers=SAFE)

    @router.post('/unmount-batch')
    def unmount_batch(data:BatchInput,user=Depends(current_user)):
        from starlette.responses import JSONResponse
        try:result=release_confirmed_batch(components,user,data.entries,expected=data.digest)
        except ValueError:raise fail(422,'Invalid release plan') from None
        return JSONResponse(result,headers=SAFE)
    return router
