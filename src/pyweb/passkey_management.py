"""Opt-in authenticated passkey management, independent of WebAuthn ceremonies."""
from typing import Annotated,Literal
import time
from fastapi import APIRouter,Depends,HTTPException,Path,Query
from pydantic import BaseModel,ConfigDict,Field
from sqlalchemy import select,delete,func,update
from .passkeys import Passkeys,Passkey,Ceremony
from .auth import User
from .fortify import AccountRoute

Key=Annotated[str,Field(pattern=r"^[A-Za-z0-9_-]{1,1024}$")]
PathKey=Annotated[str,Path(pattern=r"^[A-Za-z0-9_-]{1,1024}$")]
Purpose=Literal["register","login"]
class Selection(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    keys:list[Key]=Field(min_length=1,max_length=100)
    confirmed:bool
class Confirm(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    confirmed:bool
class SelectionConflict(Exception):pass

def passkey_management_router(auth,service):
    if not isinstance(service,Passkeys) or service.db is not auth.db:raise TypeError("Matching passkey service required")
    current=getattr(auth,"current_user",None);recent=getattr(auth,"recent_user",None)
    if not callable(current) or not callable(recent):raise ValueError("Install Fortify first")
    router=APIRouter(prefix="/account/passkeys",route_class=AccountRoute)
    def identity(user):
        uid=user.get("id") if isinstance(user,dict) else None
        if type(uid) is not int or not 1<=uid<2**63:raise HTTPException(401,"Authentication required")
        return uid
    @router.get("")
    def inventory(after:str=Query("",max_length=1024,pattern=r"^[A-Za-z0-9_-]*$"),limit:int=Query(20,ge=1,le=100),user=Depends(current)):
        return service.inventory(identity(user),after=after,limit=limit)
    @router.get("/status")
    def status(user=Depends(current)):
        uid=identity(user)
        return {"count":service.count(uid)}
    @router.get("/ceremonies")
    def ceremonies(user=Depends(current)):
        uid=identity(user);now=int(time.time())
        with auth.db.transaction() as s:
            rows=s.execute(select(Ceremony.purpose,func.count()).where(Ceremony.user_id==uid,Ceremony.expires>now).group_by(Ceremony.purpose)).all()
        return {"register":dict(rows).get("register",0),"login":dict(rows).get("login",0)}
    @router.get("/keys/{key}")
    def key_details(key:PathKey,user=Depends(current)):
        uid=identity(user)
        with auth.db.transaction() as s:
            row=s.scalar(select(Passkey.id).where(Passkey.id==key,Passkey.user_id==uid))
            if row is None:raise HTTPException(404,"Passkey unavailable")
            return {"id":row}
    @router.post("/ceremonies/{purpose}/cancel")
    def cancel(purpose:Purpose,data:Confirm,user=Depends(recent)):
        if not data.confirmed:raise HTTPException(403,"Confirmation required")
        return {"cancelled":service.cancel_ceremonies(identity(user),purpose)}
    @router.post("/revoke-selection")
    def revoke(data:Selection,user=Depends(recent)):
        uid=identity(user)
        if not data.confirmed:raise HTTPException(403,"Confirmation required")
        if len(set(data.keys))!=len(data.keys):raise HTTPException(422,"Duplicate passkeys")
        try:
            with auth.db.transaction() as s:
                if s.execute(update(User).where(User.id==uid).values(email=User.email)).rowcount!=1:
                    raise HTTPException(401,"Unknown account")
                changed=s.execute(delete(Passkey).where(Passkey.user_id==uid,Passkey.id.in_(data.keys))).rowcount
                if changed!=len(data.keys):raise SelectionConflict()
                # A pending login must not survive a key revocation.
                s.execute(delete(Ceremony).where(Ceremony.user_id==uid,Ceremony.purpose=="login"))
        except SelectionConflict:raise HTTPException(409,"Passkey selection unavailable") from None
        return {"revoked":changed}
    return router

def install_passkey_management(app,auth,service,*,prefix="/api"):
    if getattr(app.state,"mss_passkey_management_installed",False):return False
    app.include_router(passkey_management_router(auth,service),prefix=prefix)
    app.state.mss_passkey_management_installed=True
    return True
