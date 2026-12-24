"""Session management with opaque signed handles and current-session protection."""
import time
from sqlalchemy import select,delete,update
import re
from .orm_tools import sync_call
from fastapi import APIRouter,Depends,Request,HTTPException,Response
from .security import BrowserSession,digest,Signer
class Sessions:
    def __init__(self,auth,signing_key):
        self.auth=auth;self.signer=Signer(signing_key)
    def _active(self,s,user,raw):
        uid=user.get("id") if isinstance(user,dict) else None
        if type(uid) is not int or not 1<=uid<2**63 or not isinstance(raw,str) or not 1<=len(raw)<=256:
            raise PermissionError("Active session required")
        try:current=digest(raw)
        except UnicodeError:raise PermissionError("Active session required") from None
        now=int(time.time())
        locked=s.execute(update(BrowserSession).where(
            BrowserSession.digest==current,BrowserSession.user_id==uid,
            BrowserSession.expires>now).values(expires=BrowserSession.expires)).rowcount
        if locked!=1:raise PermissionError("Active session required")
        return uid,current,now

    def list(self,user,raw,*,limit=50):
        if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid limit")
        with self.auth.db.transaction() as s:
            uid,current,now=self._active(s,user,raw)
            rows=s.scalars(select(BrowserSession).where(BrowserSession.user_id==uid,BrowserSession.expires>now).order_by(BrowserSession.expires.desc(),BrowserSession.digest).limit(limit)).all()
            return [{"handle":self.signer.sign(["session",uid,r.digest],ttl=300),"expires":r.expires,"current":r.digest==current} for r in rows]
    def revoke(self,user,raw,handle):
        if not isinstance(handle,str) or not 1<=len(handle)<=1024:raise ValueError("Invalid session handle")
        data=self.signer.verify(handle)
        if (not isinstance(data,list) or len(data)!=3 or data[0]!="session"
                or type(data[1]) is not int or not isinstance(data[2],str)
                or not re.fullmatch(r"[a-f0-9]{64}",data[2])):
            raise ValueError("Invalid session handle")
        if not isinstance(user,dict) or type(user.get("id")) is not int or data[1]!=user["id"]:
            raise ValueError("Invalid session handle")
        with self.auth.db.transaction() as s:
            uid,current,now=self._active(s,user,raw)
            if data[2]==current:raise ValueError("Use logout for the current session")
            return s.execute(delete(BrowserSession).where(BrowserSession.user_id==uid,
                BrowserSession.digest==data[2],BrowserSession.expires>now)).rowcount==1

    def revoke_others(self,user,raw):
        with self.auth.db.transaction() as s:
            uid,current,_=self._active(s,user,raw)
            return s.execute(delete(BrowserSession).where(BrowserSession.user_id==uid,
                BrowserSession.digest!=current)).rowcount


def session_router(auth,signing_key,authorize):
    if not callable(authorize):raise TypeError("Explicit policy required")
    service=Sessions(auth,signing_key);current=auth.guards.require("web")
    router=APIRouter(prefix="/account/browser-sessions")
    @router.get("")
    def listing(request:Request,response:Response,user=Depends(current)):
        if sync_call(authorize,user,"list") is not True:raise HTTPException(403,"Denied",headers={"Cache-Control":"no-store"})
        response.headers["Cache-Control"]="no-store"
        try:return service.list(user,request.cookies.get(auth.sessions.cookie,""))
        except PermissionError:raise HTTPException(401,"Active session required",headers={"Cache-Control":"no-store"}) from None
    @router.post("/revoke-others")
    def revoke_others(request:Request,response:Response,user=Depends(current)):
        if sync_call(authorize,user,"revoke-others") is not True:
            raise HTTPException(403,"Denied",headers={"Cache-Control":"no-store"})
        try:removed=service.revoke_others(user,request.cookies.get(auth.sessions.cookie,""))
        except PermissionError:raise HTTPException(401,"Active session required",headers={"Cache-Control":"no-store"}) from None
        response.headers["Cache-Control"]="no-store"
        return {"revoked":removed}
    @router.delete("/{handle}",status_code=204)
    def revoke(handle:str,request:Request,user=Depends(current)):
        if sync_call(authorize,user,"revoke") is not True:raise HTTPException(403,"Denied",headers={"Cache-Control":"no-store"})
        try:ok=service.revoke(user,request.cookies.get(auth.sessions.cookie,""),handle)
        except PermissionError:raise HTTPException(401,"Active session required",headers={"Cache-Control":"no-store"}) from None
        except (ValueError,TypeError,IndexError):raise HTTPException(400,"Invalid session",headers={"Cache-Control":"no-store"}) from None
        if not ok:raise HTTPException(404,"Session unavailable",headers={"Cache-Control":"no-store"})
        return Response(status_code=204,headers={"Cache-Control":"no-store"})
    return router
