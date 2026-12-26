"""Browser-session inventory with credential-bound review handles and atomic revocation."""
import time
import re
from typing import Literal,Annotated
from fastapi import APIRouter,Depends,HTTPException,Request,Query
from pydantic import BaseModel,ConfigDict,Field
from sqlalchemy import select,delete,update,func,case,true
from .auth import User
from .security import BrowserSession,Signer,digest
from .fortify import AccountRoute
from .orm_tools import sync_call

class Selection(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    handles:list[Annotated[str,Field(min_length=1,max_length=2048)]]=Field(min_length=1,max_length=100)
    confirmed:bool

class Confirm(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    confirmed:bool

class SelectionConflict(Exception):pass

def browser_session_inventory_router(auth,*,signing_key,authorize,ttl=300):
    if not callable(authorize):raise TypeError("Explicit session policy required")
    if type(ttl) is not int or not 30<=ttl<=600:raise ValueError("Invalid handle lifetime")
    recent=getattr(auth,"recent_auth",None)
    if not callable(getattr(recent,"status",None)):raise ValueError("Install Fortify first")
    web=auth.guards.require("web");signer=Signer(signing_key)
    router=APIRouter(prefix="/account/session-inventory",route_class=AccountRoute)

    def current(request:Request,user=Depends(web)):
        if request.headers.getlist("authorization"):raise HTTPException(401,"Browser session required")
        raw=request.cookies.get(auth.sessions.cookie,"")
        if not re.fullmatch(r"[A-Za-z0-9_-]{43}",raw):raise HTTPException(401,"Browser session required")
        return user,digest(raw)

    def permit(request,context,action,*,sensitive=False):
        user,key=context
        uid=user.get("id") if isinstance(user,dict) else None
        if type(uid) is not int or not 1<=uid<2**63:raise HTTPException(401,"Authentication required")
        if sync_call(authorize,user,action) is not True:raise HTTPException(403,"Session operation denied")
        if sensitive and not recent.status(request,user)["confirmed"]:
            raise HTTPException(403,"Recent password confirmation required")
        return user["id"],key

    def active(session,uid,key,now):
        # Serialize same-owner operations before taking individual session locks.
        if session.execute(update(User).where(User.id==uid).values(email=User.email)).rowcount!=1:
            raise HTTPException(401,"Browser session unavailable")
        changed=session.execute(update(BrowserSession).where(BrowserSession.user_id==uid,
            BrowserSession.digest==key,BrowserSession.expires>now).values(expires=BrowserSession.expires)).rowcount
        if changed!=1:raise HTTPException(401,"Browser session unavailable")

    def handle(uid,key,target,purpose):
        return signer.sign_for(purpose,{"uid":uid,"current":key,"target":target},ttl=ttl)

    def decode(value,uid,key,purpose):
        if not isinstance(value,str) or not 1<=len(value)<=2048:raise HTTPException(422,"Invalid session handle")
        try:
            payload=signer.verify_object(purpose,value)
            if set(payload)!={"uid","current","target"} or type(payload["uid"]) is not int or payload["uid"]!=uid or payload["current"]!=key or not isinstance(payload["target"],str) or not re.fullmatch(r"[a-f0-9]{64}",payload["target"]):
                raise ValueError("Invalid handle")
            return payload["target"]
        except (ValueError,TypeError,KeyError):
            raise HTTPException(422,"Invalid or expired session handle") from None

    @router.get("/sessions")
    def sessions(request:Request,state:Literal["active","expired","all"]="active",
                 after:str=Query("",max_length=2048),limit:int=Query(20,ge=1,le=100),context=Depends(current)):
        uid,key=permit(request,context,"list");now=int(time.time())
        cursor=decode(after,uid,key,"session-inventory-cursor:"+state) if after else ""
        stmt=select(BrowserSession).where(BrowserSession.user_id==uid,BrowserSession.digest>cursor)
        if state=="active":stmt=stmt.where(BrowserSession.expires>now)
        elif state=="expired":stmt=stmt.where(BrowserSession.expires<=now)
        with auth.db.transaction() as s:
            active(s,uid,key,now)
            rows=list(s.scalars(stmt.order_by(BrowserSession.digest).limit(limit+1)))
            return {"data":[{"handle":handle(uid,key,row.digest,"session-inventory-target"),"expires":row.expires,
                            "current":row.digest==key,"active":row.expires>now} for row in rows[:limit]],
                    "next_after":handle(uid,key,rows[limit-1].digest,"session-inventory-cursor:"+state) if len(rows)>limit else None}

    @router.get("/snapshot")
    def snapshot(request:Request,state:Literal["active","expired","all"]="active",
                 after:str=Query("",max_length=2048),limit:int=Query(20,ge=1,le=100),context=Depends(current)):
        uid,key=permit(request,context,"list");now=int(time.time())
        cursor=decode(after,uid,key,"session-inventory-cursor:"+state) if after else ""
        owned=BrowserSession.user_id==uid
        page=select(BrowserSession.digest.label("key"),BrowserSession.expires.label("expiry")).where(owned,BrowserSession.digest>cursor)
        if state=="active":page=page.where(BrowserSession.expires>now)
        elif state=="expired":page=page.where(BrowserSession.expires<=now)
        page=page.order_by(BrowserSession.digest).limit(limit+1).subquery()
        totals=select(func.count().label("total"),func.coalesce(func.sum(case((BrowserSession.expires>now,1),else_=0)),0).label("live")).where(owned).subquery()
        with auth.db.transaction() as session:
            active(session,uid,key,now)
            rows=session.execute(select(totals.c.total,totals.c.live,page.c.key,page.c.expiry).select_from(totals.outerjoin(page,true())).order_by(page.c.key)).all()
            total,live=rows[0][:2]
            entries=[(row[2],row[3]) for row in rows if row[2] is not None]
            return {"counts":{"total":total,"active":live,"expired":total-live,"other_active":max(0,live-1)},
                    "data":[{"handle":handle(uid,key,target,"session-inventory-target"),"expires":expiry,"current":target==key,"active":expiry>now} for target,expiry in entries[:limit]],
                    "next_after":handle(uid,key,entries[limit-1][0],"session-inventory-cursor:"+state) if len(entries)>limit else None}

    @router.get("/counts")
    def counts(request:Request,context=Depends(current)):
        uid,key=permit(request,context,"list");now=int(time.time())
        with auth.db.transaction() as s:
            active(s,uid,key,now)
            total,live=s.execute(select(func.count(),func.coalesce(func.sum(case((BrowserSession.expires>now,1),else_=0)),0)).where(BrowserSession.user_id==uid)).one()
            return {"total":total,"active":live,"expired":total-live,"other_active":live-1}

    @router.post("/revoke-selection")
    def revoke_selection(data:Selection,request:Request,context=Depends(current)):
        uid,key=permit(request,context,"revoke-selection",sensitive=True)
        if not data.confirmed:raise HTTPException(403,"Confirmation required")
        selected=[decode(h,uid,key,"session-inventory-target") for h in data.handles]
        if len(set(selected))!=len(selected) or key in selected:raise HTTPException(422,"Invalid session selection")
        try:
            with auth.db.transaction() as s:
                active(s,uid,key,int(time.time()))
                changed=s.execute(delete(BrowserSession).where(BrowserSession.user_id==uid,BrowserSession.digest.in_(selected))).rowcount
                if changed!=len(selected):raise SelectionConflict()
        except SelectionConflict:raise HTTPException(409,"Session selection changed") from None
        return {"revoked":changed}

    @router.post("/revoke-others")
    def revoke_others(data:Confirm,request:Request,context=Depends(current)):
        uid,key=permit(request,context,"revoke-others",sensitive=True)
        if not data.confirmed:raise HTTPException(403,"Confirmation required")
        with auth.db.transaction() as s:
            active(s,uid,key,int(time.time()))
            return {"revoked":s.execute(delete(BrowserSession).where(BrowserSession.user_id==uid,BrowserSession.digest!=key)).rowcount}

    @router.post("/prune-expired")
    def prune_expired(request:Request,limit:int=Query(100,ge=1,le=500),context=Depends(current)):
        uid,key=permit(request,context,"prune-expired",sensitive=True);now=int(time.time())
        with auth.db.transaction() as s:
            active(s,uid,key,now)
            keys=list(s.scalars(select(BrowserSession.digest).where(BrowserSession.user_id==uid,BrowserSession.expires<=now).order_by(BrowserSession.digest).limit(limit+1)))
            removed=s.execute(delete(BrowserSession).where(BrowserSession.user_id==uid,BrowserSession.digest.in_(keys[:limit]),BrowserSession.expires<=now)).rowcount if keys else 0
            return {"removed":removed,"more":len(keys)>limit}
    return router

def install_browser_session_inventory(app,auth,*,signing_key,authorize,prefix="/api",ttl=300):
    if getattr(app.state,"mss_browser_session_inventory",False):return False
    app.include_router(browser_session_inventory_router(auth,signing_key=signing_key,authorize=authorize,ttl=ttl),prefix=prefix)
    app.state.mss_browser_session_inventory=True
    return True
