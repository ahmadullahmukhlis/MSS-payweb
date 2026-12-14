"""Account-wide OAuth client visibility and revocation without exposing credentials."""
import re,time
from sqlalchemy import select,delete,func
from fastapi import APIRouter,Depends,HTTPException,Response
from .oauth import OAuthGrant,SAFE
from .security import BrowserSession

class Connections:
    def __init__(self,server):self.server=server;self.db=server.db
    def listing(self,uid):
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
        if not isinstance(client_id,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",client_id):raise ValueError("Invalid client")
        with self.db.transaction() as s:
            return s.execute(delete(OAuthGrant).where(OAuthGrant.client_id==client_id,
                OAuthGrant.session_id.in_(select(BrowserSession.digest).where(BrowserSession.user_id==uid)))).rowcount

def connections_router(server,current_user,authorize):
    if not callable(authorize):raise TypeError("Policy required")
    service=Connections(server);router=APIRouter(prefix="/account/oauth-connections")
    @router.get("")
    def listing(response:Response,user=Depends(current_user)):
        if authorize(user,"list",None) is not True:raise HTTPException(403,"Denied",headers=SAFE)
        response.headers.update(SAFE)
        return service.listing(user["id"])
    @router.delete("/{client_id}",status_code=204)
    def disconnect(client_id:str,user=Depends(current_user)):
        if authorize(user,"disconnect",client_id) is not True:raise HTTPException(403,"Denied",headers=SAFE)
        try:service.disconnect(user["id"],client_id)
        except ValueError:raise HTTPException(422,"Invalid client",headers=SAFE) from None
        return Response(status_code=204,headers=SAFE)
    return router
