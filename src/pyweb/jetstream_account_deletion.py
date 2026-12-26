"""Reviewed, opt-in Jetstream account deletion with transactional application cleanup."""
import hashlib
import hmac
from fastapi import APIRouter,Depends,HTTPException,Request,Response
from pydantic import BaseModel,ConfigDict,Field
from sqlalchemy import select,update,delete,inspect,func
from sqlalchemy.exc import IntegrityError
from .auth import User
from .teams import Team
from .security import Signer
from .orm_tools import sync_call
from .fortify import AccountRoute

class DeleteAccount(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    email:str=Field(min_length=3,max_length=254)
    review:str=Field(min_length=1,max_length=4096)
    confirmed:bool

def account_deletion_router(auth,*,signing_key,authorize,cleanup,ttl=180):
    """cleanup(session, user_id) must perform DB-only application cleanup and return True.

    This router is deliberately not automatically mounted. The application owns
    retention, billing, external resources, legal holds, and custom relations.
    """
    current=getattr(auth,"current_user",None);recent=getattr(auth,"recent_user",None)
    recent_auth=getattr(auth,"recent_auth",None)
    if not all(callable(v) for v in (current,recent,authorize,cleanup)) or not callable(getattr(recent_auth,"binding",None)):
        raise TypeError("Fortify and explicit deletion policy/cleanup required")
    if type(ttl) is not int or not 30<=ttl<=300:raise ValueError("Invalid review lifetime")
    signer=Signer(signing_key)
    router=APIRouter(prefix="/account/deletion",route_class=AccountRoute)
    def identity(user):
        uid=user.get("id") if isinstance(user,dict) else None
        if type(uid) is not int or not 1<=uid<2**63:raise HTTPException(401,"Authentication required")
        return uid
    def snapshot(s,uid,request):
        row=s.get(User,uid)
        if row is None:raise HTTPException(401,"Unknown account")
        teams=0
        if inspect(s.connection()).has_table(Team.__tablename__):
            teams=s.scalar(select(func.count()).select_from(Team).where(Team.owner_id==uid))
        context={"id":row.id,"email":row.email,"owned_teams":teams}
        proof={"id":row.id,"email_digest":hashlib.sha256(row.email.encode()).hexdigest(),
               "version":hashlib.sha256(row.password_hash.encode()).hexdigest(),
               "credential":recent_auth.binding(request),"owned_teams":teams}
        return context,proof
    def permit(s,context,action):
        if sync_call(authorize,s,context,action) is not True:raise HTTPException(403,"Account deletion denied")
    @router.get("/eligibility")
    def eligibility(request:Request,user=Depends(current)):
        with auth.db.transaction() as s:
            context,_=snapshot(s,identity(user),request)
            permit(s,context,"review")
            return {"eligible":context["owned_teams"]==0,"owned_teams":context["owned_teams"],
                    "reason":"transfer_owned_teams" if context["owned_teams"] else None}
    @router.post("/review")
    def review(request:Request,user=Depends(recent)):
        with auth.db.transaction() as s:
            context,proof=snapshot(s,identity(user),request)
            permit(s,context,"review")
            if context["owned_teams"]:raise HTTPException(409,"Transfer or remove owned teams first")
            return {"email":context["email"],"review":signer.sign_for("account-deletion",proof,ttl=ttl),"expires_in":ttl}
    @router.post("/confirm",status_code=204)
    def confirm(data:DeleteAccount,request:Request,user=Depends(recent)):
        uid=identity(user)
        if data.confirmed is not True:raise HTTPException(403,"Explicit deletion confirmation required")
        try:reviewed=signer.verify_object("account-deletion",data.review)
        except ValueError:raise HTTPException(409,"Deletion review unavailable") from None
        try:
            with auth.db.transaction() as s:
                if s.execute(update(User).where(User.id==uid).values(email=User.email)).rowcount!=1:
                    raise HTTPException(401,"Unknown account")
                # PostgreSQL foreign-key inserts take KEY SHARE locks. A
                # FOR UPDATE lock prevents new ownership references appearing
                # between the owned-team check and the cascading user deletion.
                s.execute(select(User.id).where(User.id==uid).with_for_update()).scalar_one()
                context,proof=snapshot(s,uid,request)
                permit(s,context,"delete")
                if reviewed!=proof or not hmac.compare_digest(data.email.encode(),context["email"].encode()):
                    raise HTTPException(409,"Account review changed")
                if context["owned_teams"]:raise HTTPException(409,"Transfer or remove owned teams first")
                if sync_call(cleanup,s,uid) is not True:
                    raise HTTPException(409,"Application cleanup denied")
                if s.execute(delete(User).where(User.id==uid)).rowcount!=1:
                    raise HTTPException(409,"Account deletion conflict")
        except IntegrityError:raise HTTPException(409,"Account has retained dependencies") from None
        response=Response(status_code=204)
        response.delete_cookie(auth.sessions.cookie,path="/",secure=auth.sessions.secure,httponly=True,samesite="strict")
        return response
    return router

def install_account_deletion(app,auth,*,signing_key,authorize,cleanup,prefix="/api",ttl=180):
    if getattr(app.state,"mss_account_deletion_installed",False):return False
    app.include_router(account_deletion_router(auth,signing_key=signing_key,authorize=authorize,cleanup=cleanup,ttl=ttl),prefix=prefix)
    app.state.mss_account_deletion_installed=True
    return True
