"""Session management with opaque signed handles and current-session protection."""
import time
from sqlalchemy import select,delete
from fastapi import APIRouter,Depends,Request,HTTPException,Response
from .security import BrowserSession,digest,Signer
class Sessions:
    def __init__(self,auth,signing_key):
        self.auth=auth;self.signer=Signer(signing_key)
    def list(self,user,raw,*,limit=50):
        if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid limit")
        uid=user["id"];now=int(time.time());current=digest(raw)
        with self.auth.db.transaction() as s:
            rows=s.scalars(select(BrowserSession).where(BrowserSession.user_id==uid,BrowserSession.expires>now).order_by(BrowserSession.expires.desc(),BrowserSession.digest).limit(limit)).all()
            return [{"handle":self.signer.sign(["session",uid,r.digest],ttl=300),"expires":r.expires,"current":r.digest==current} for r in rows]
    def revoke(self,user,raw,handle):
        if not isinstance(handle,str) or len(handle)>1024:raise ValueError("Invalid session handle")
        data=self.signer.verify(handle)
        if not isinstance(data,list) or len(data)!=3 or data[:2]!=["session",user["id"]] or not isinstance(data[2],str):raise ValueError("Invalid session handle")
        if data[2]==digest(raw):raise ValueError("Use logout for the current session")
        with self.auth.db.transaction() as s:
            return s.execute(delete(BrowserSession).where(BrowserSession.user_id==user["id"],BrowserSession.digest==data[2])).rowcount==1
    def revoke_others(self,user,raw):
        uid=user.get("id") if isinstance(user,dict) else None
        if type(uid) is not int or uid<=0 or not isinstance(raw,str) or not raw:
            raise PermissionError("Active session required")
        current=digest(raw)
        with self.auth.db.transaction() as s:
            active=s.get(BrowserSession,current)
            if active is None or active.user_id!=uid or active.expires<=int(time.time()):
                raise PermissionError("Active session required")
            return s.execute(delete(BrowserSession).where(BrowserSession.user_id==uid,BrowserSession.digest!=current)).rowcount

def session_router(auth,signing_key,authorize):
    if not callable(authorize):raise TypeError("Explicit policy required")
    service=Sessions(auth,signing_key);current=auth.guards.require("web")
    router=APIRouter(prefix="/account/browser-sessions")
    @router.get("")
    def listing(request:Request,response:Response,user=Depends(current)):
        if authorize(user,"list") is not True:raise HTTPException(403,"Denied")
        response.headers["Cache-Control"]="no-store"
        return service.list(user,request.cookies[auth.sessions.cookie])
    @router.post("/revoke-others")
    def revoke_others(request:Request,response:Response,user=Depends(current)):
        if authorize(user,"revoke-others") is not True:
            raise HTTPException(403,"Denied")
        try:removed=service.revoke_others(user,request.cookies.get(auth.sessions.cookie,""))
        except PermissionError:raise HTTPException(401,"Active session required") from None
        response.headers["Cache-Control"]="no-store"
        return {"revoked":removed}
    @router.delete("/{handle}",status_code=204)
    def revoke(handle:str,request:Request,user=Depends(current)):
        if authorize(user,"revoke") is not True:raise HTTPException(403,"Denied")
        try:ok=service.revoke(user,request.cookies[auth.sessions.cookie],handle)
        except (ValueError,TypeError,IndexError):raise HTTPException(400,"Invalid session") from None
        if not ok:raise HTTPException(404,"Session unavailable")
        return Response(status_code=204,headers={"Cache-Control":"no-store"})
    return router
