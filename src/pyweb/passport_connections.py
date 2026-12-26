"""Account-wide OAuth client visibility and revocation without exposing credentials."""
import re,time
from sqlalchemy import select,delete,func
from fastapi import APIRouter,Depends,HTTPException,Response
from .oauth import OAuthGrant,SAFE
from .security import BrowserSession
from .orm_tools import sync_call
from pydantic import BaseModel,ConfigDict,Field,field_validator
from fastapi import Query

def _owner(uid):
    if type(uid) is not int or not 1<=uid<2**63:raise ValueError('Invalid owner')
    return uid

def _client(client_id):
    if not isinstance(client_id,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',client_id):raise ValueError('Invalid client')
    return client_id

class DisconnectInput(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    clients:list[str]=Field(min_length=1,max_length=100)

    @field_validator("clients")
    @classmethod
    def validate_clients(cls,values):
        values=[_client(v) for v in values]
        if len(set(values))!=len(values):raise ValueError("Duplicate client")
        return values

class Connections:
    def __init__(self,server):self.server=server;self.db=server.db
    def listing(self,uid):
        _owner(uid)
        now=int(time.time())
        with self.db.transaction() as s:
            rows=s.execute(select(OAuthGrant.client_id,func.count(),func.max(OAuthGrant.expires))
                .join(BrowserSession,OAuthGrant.session_id==BrowserSession.digest)
                .where(BrowserSession.user_id==uid,BrowserSession.expires>now,OAuthGrant.expires>now,OAuthGrant.kind=="access")
                .group_by(OAuthGrant.client_id).order_by(OAuthGrant.client_id).limit(101)).all()
        if len(rows)>100:raise ValueError("Too many connected applications")
        return [{"client_id":cid,"name":self.server.clients[cid].name,"active_tokens":n,"expires":expiry}
                for cid,n,expiry in rows if cid in self.server.clients]
    def disconnect(self,uid,client_id):
        _owner(uid)
        if not isinstance(client_id,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",client_id):raise ValueError("Invalid client")
        with self.db.transaction() as s:
            return s.execute(delete(OAuthGrant).where(OAuthGrant.client_id==client_id,
                OAuthGrant.session_id.in_(select(BrowserSession.digest).where(BrowserSession.user_id==uid)))).rowcount

    def page(self,uid,*,after="",limit=20):
        _owner(uid)
        if after!="":_client(after)
        if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid page")
        now=int(time.time())
        clients=dict(self.server.clients)
        with self.db.transaction() as s:
            rows=s.execute(select(OAuthGrant.client_id,func.count(),func.max(OAuthGrant.expires))
                .join(BrowserSession,OAuthGrant.session_id==BrowserSession.digest)
                .where(BrowserSession.user_id==uid,BrowserSession.expires>now,
                    OAuthGrant.expires>now,OAuthGrant.kind=="access",
                    OAuthGrant.client_id>after,OAuthGrant.client_id.in_(clients))
                .group_by(OAuthGrant.client_id).order_by(OAuthGrant.client_id).limit(limit+1)).all()
        return {"data":[{"client_id":cid,"name":clients[cid].name,"active_tokens":n,"expires":expiry}
                        for cid,n,expiry in rows[:limit]],
                "next_after":rows[limit-1][0] if len(rows)>limit else None}

    def disconnect_many(self,uid,clients,*,actor,authorize):
        _owner(uid)
        if not isinstance(clients,(list,tuple)) or not 1<=len(clients)<=100:
            raise ValueError("Invalid client selection")
        keys=tuple(_client(c) for c in clients)
        if len(set(keys))!=len(keys):raise ValueError("Duplicate client")
        if actor is None or not callable(authorize) or any(
            sync_call(authorize,actor,"disconnect",c) is not True for c in keys):
            raise PermissionError("Denied")
        with self.db.transaction() as s:
            removed=s.execute(delete(OAuthGrant).where(OAuthGrant.client_id.in_(keys),
                OAuthGrant.session_id.in_(select(BrowserSession.digest).where(BrowserSession.user_id==uid)))).rowcount
        return {"revoked":removed,"clients":list(keys)}

def connections_router(server,current_user,authorize):
    if not callable(current_user) or not callable(authorize):raise TypeError("Policy required")
    service=Connections(server);router=APIRouter(prefix="/account/oauth-connections")
    @router.get("")
    def listing(response:Response,user=Depends(current_user)):
        if user is None or sync_call(authorize,user,"list",None) is not True:raise HTTPException(403,"Denied",headers=SAFE)
        response.headers.update(SAFE)
        return service.listing(user["id"])
    @router.get("/page")
    def page(response:Response,after:str=Query("",max_length=128),limit:int=Query(20,ge=1,le=100),user=Depends(current_user)):
        if user is None or sync_call(authorize,user,"list",None) is not True:raise HTTPException(403,"Denied",headers=SAFE)
        response.headers.update(SAFE)
        try:return service.page(user["id"],after=after,limit=limit)
        except ValueError:raise HTTPException(422,"Invalid page",headers=SAFE) from None

    @router.post("/disconnect-batch")
    def batch(data:DisconnectInput,response:Response,user=Depends(current_user)):
        if user is None:raise HTTPException(403,"Denied",headers=SAFE)
        response.headers.update(SAFE)
        try:return service.disconnect_many(user["id"],data.clients,actor=user,authorize=authorize)
        except PermissionError:raise HTTPException(403,"Denied",headers=SAFE) from None
        except ValueError:raise HTTPException(422,"Invalid client",headers=SAFE) from None

    @router.delete("/{client_id}",status_code=204)
    def disconnect(client_id:str,user=Depends(current_user)):
        if user is None or sync_call(authorize,user,"disconnect",client_id) is not True:raise HTTPException(403,"Denied",headers=SAFE)
        try:service.disconnect(user["id"],client_id)
        except ValueError:raise HTTPException(422,"Invalid client",headers=SAFE) from None
        return Response(status_code=204,headers=SAFE)
    return router
