"""Fortify-inspired account workflows with application-owned mail delivery."""
import hashlib, logging
from fastapi import APIRouter,Depends,HTTPException,Request,Response
from pydantic import BaseModel,Field,ConfigDict
from fastapi.routing import APIRoute
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy import delete,select
from argon2.exceptions import VerificationError,InvalidHashError
from .auth import User,Token
from .accounts import AccountState,AccountAction
from .security import BrowserSession
from .recovery import RecoveryCode,RecoveryCodes

class AccountRoute(APIRoute):
    """Never cache account responses or echo rejected credential values."""
    def get_route_handler(self):
        original = super().get_route_handler()
        async def handle(request):
            try:
                response = await original(request)
            except RequestValidationError as exc:
                # Pydantic's default errors include the rejected input, which can
                # be a password, MFA code, reset token or a complete request body.
                errors = [{"loc": list(e["loc"]), "type": e["type"], "msg": "Invalid value"}
                          for e in exc.errors()]
                response = JSONResponse({"detail": errors}, status_code=422)
            except StarletteHTTPException as exc:
                headers = {k: v for k, v in (exc.headers or {}).items()
                           if k.lower() != "cache-control"}
                response = JSONResponse({"detail": exc.detail}, status_code=exc.status_code, headers=headers)
            response.headers["Cache-Control"] = "private, no-store"
            return response
        return handle

class Payload(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
class Email(Payload):
    email:str=Field(min_length=3,max_length=254,pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
class Action(Payload):
    token:str=Field(min_length=43,max_length=43,pattern=r"^[A-Za-z0-9_-]+$")
class Reset(Action):
    password:str=Field(min_length=12,max_length=256)
    password_confirmation:str=Field(min_length=12,max_length=256)
class Confirm(Payload):
    password:str=Field(min_length=12,max_length=256)
    otp:str|None=Field(default=None,min_length=6,max_length=6,pattern=r"^[0-9]{6}$")
    recovery_code:str|None=Field(default=None,min_length=1,max_length=32)
class DeleteAccount(Confirm):
    confirmation: str = Field(pattern=r'^DELETE
    email:str=Field(min_length=3,max_length=254,pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
class Change(Confirm):
    new_password:str=Field(min_length=12,max_length=256)
    password_confirmation:str=Field(min_length=12,max_length=256)

def fortify_router(auth,deliver,*,limiter,account_limiter=None,recent=None):
    """deliver(email,purpose,token) must securely enqueue mail, never log tokens."""
    router=APIRouter(prefix="/account",tags=["account"],route_class=AccountRoute)
    db=auth.db
    from .recent_auth import RecentAuthentication
    recent=RecentAuthentication(auth) if recent is None else recent
    auth.recent_auth=recent
    auth.recent_user=recent.dependency()
    account_limiter=limiter if account_limiter is None else account_limiter
    def allowed_reset(email):
        key=hashlib.sha256(email.casefold().encode()).hexdigest()
        return account_limiter.allow('account:reset:'+key) is True
    def admit(backend,key):
        if backend.allow(key) is True:
            return
        headers={}
        retry=getattr(backend,"retry_after",None)
        if callable(retry):
            seconds=retry(key)
            if type(seconds) is int and seconds>0:
                headers["Retry-After"]=str(seconds)
        raise HTTPException(429,"Too many attempts",headers=headers)
    def limited(request:Request):
        admit(limiter,"account:"+ (request.client.host if request.client else "unknown"))
    def account_admission(user,action):
        uid=user.get("id") if isinstance(user,dict) else None
        if type(uid) is not int or not 1<=uid<2**63:
            raise HTTPException(401,"Authentication required")
        admit(account_limiter,"account:"+action+":"+str(uid))
    def no_cache(response:Response):
        response.headers["Cache-Control"]="no-store"
    def revoke(session,uid):
        session.execute(delete(Token).where(Token.user_id==uid))
        session.execute(delete(BrowserSession).where(BrowserSession.user_id==uid))
        from .account_token_revocation import revoke_personal_tokens
        revoke_personal_tokens(session,uid)
    def confirm(session,uid,data):
        user=session.get(User,uid)
        try:valid=auth.hasher.verify(user.password_hash if user else auth.dummy,data.password)
        except (VerificationError,InvalidHashError):valid=False
        if not user or not valid or not auth.accounts.check_mfa(session,uid,data.otp,data.recovery_code):
            raise HTTPException(401,"Invalid credentials or verification code")
        return user
    @router.post("/password/confirm",dependencies=[Depends(limited)])
    def confirm_password(data:Confirm,request:Request,response:Response,user=Depends(auth.current_user)):
        no_cache(response)
        account_admission(user,"confirm")
        with db.transaction() as session:
            account=confirm(session,user["id"],data)
            proof=recent.issue(request,account)
        return {"confirmation_token":proof,"expires_in":recent.ttl}
    @router.get("/password/confirmation")
    def confirmation_status(request:Request,response:Response,user=Depends(auth.current_user)):
        no_cache(response)
        return recent.status(request,user)
    @router.post("/password/forgot",status_code=202,dependencies=[Depends(limited)])
    def forgot(data:Email,response:Response):
        no_cache(response)
        accepted={"message":"If eligible, instructions will be sent"}
        if not callable(deliver):raise HTTPException(503,"Mail delivery is not configured")
        if not allowed_reset(data.email): return accepted
        with db.transaction() as session:
            user=session.scalar(select(User).where(User.email==data.email.casefold()))
            identity=(user.id,user.email) if user else None
        if identity:
            token=auth.accounts.issue(identity[0],"reset-password",900)
            try: deliver(identity[1],"reset-password",token)
            except Exception: logging.getLogger(__name__).warning('Password recovery delivery failed')
        return accepted
    @router.post("/password/reset",dependencies=[Depends(limited)])
    def reset(data:Reset,response:Response):
        no_cache(response)
        if data.password!=data.password_confirmation:raise HTTPException(422,"Passwords do not match")
        try:auth.accounts.reset_password(data.token,data.password)
        except ValueError:raise HTTPException(400,"Invalid or expired action") from None
        return {"reauthenticate":True}
    @router.get("/status")
    def status(response:Response,user=Depends(auth.current_user)):
        no_cache(response)
        with db.transaction() as session:
            state=session.get(AccountState,user["id"])
            return {"verified":bool(state and state.verified),"mfa_enabled":bool(state and state.mfa_secret),"recovery_codes":RecoveryCodes.count(session,user["id"])}
    @router.post("/email/send",status_code=202,dependencies=[Depends(limited)])
    def send_verification(response:Response,user=Depends(auth.current_user)):
        no_cache(response)
        if not callable(deliver):raise HTTPException(503,"Mail delivery is not configured")
        if account_limiter.allow("account:verify-email:"+str(user["id"])) is not True:
            return {"message":"If eligible, instructions will be sent"}
        with db.transaction() as session:
            state=session.get(AccountState,user["id"])
            eligible=not state or not state.verified
        if eligible:
            token=auth.accounts.issue(user["id"],"verify-email",900)
            try:deliver(user["email"],"verify-email",token)
            except Exception:logging.getLogger(__name__).warning("Verification delivery failed")
        return {"message":"If eligible, instructions will be sent"}
    @router.post("/email/verify",dependencies=[Depends(limited)])
    def verify(data:Action,response:Response):
        no_cache(response)
        try:auth.accounts.verify_email(data.token)
        except ValueError:raise HTTPException(400,"Invalid or expired action") from None
        return {"verified":True}
    @router.post("/profile/email",dependencies=[Depends(limited)])
    def profile_email(data:ProfileEmail,response:Response,user=Depends(auth.current_user)):
        from sqlalchemy.exc import IntegrityError
        no_cache(response)
        account_admission(user,"profile-email")
        try:
            with db.transaction() as session:
                account=confirm(session,user["id"],data)
                email=data.email.casefold()
                if account.email==email:return {"email":email,"reauthenticate":False}
                account.email=email
                auth.accounts.state(session,account.id).verified=0
                session.execute(delete(AccountAction).where(AccountAction.user_id==account.id))
                revoke(session,account.id)
                session.flush()
        except IntegrityError:
            raise HTTPException(409,"Email unavailable") from None
        return {"email":email,"reauthenticate":True}
    @router.get("/sessions")
    def sessions(response:Response,user=Depends(auth.current_user)):
        no_cache(response)
        return {"active":auth.sessions.active_count(user["id"]),
                "expirations":auth.sessions.active_expirations(user["id"])}
    @router.post("/password/change",dependencies=[Depends(limited)])
    def change(data:Change,response:Response,user=Depends(auth.current_user)):
        no_cache(response)
        account_admission(user,"password-change")
        if data.new_password!=data.password_confirmation:raise HTTPException(422,"Passwords do not match")
        with db.transaction() as session:
            account=confirm(session,user["id"],data)
            account.password_hash=auth.hasher.hash(data.new_password)
            session.execute(delete(AccountAction).where(AccountAction.user_id==account.id,AccountAction.purpose=="reset-password"))
            revoke(session,account.id)
        return {"reauthenticate":True}
    @router.post("/sessions/revoke",dependencies=[Depends(limited)])
    def revoke_sessions(data:Confirm,response:Response,user=Depends(auth.current_user)):
        no_cache(response)
        account_admission(user,"session-revoke")
        with db.transaction() as session:
            account=confirm(session,user["id"],data)
            revoke(session,account.id)
        return {"reauthenticate":True}
    @router.post("/mfa/disable",dependencies=[Depends(limited)])
    def disable(data:Confirm,response:Response,user=Depends(auth.current_user)):
        no_cache(response)
        account_admission(user,"mfa-disable")
        with db.transaction() as session:
            account=confirm(session,user["id"],data)
            state=session.get(AccountState,account.id)
            if not state or not state.mfa_secret:raise HTTPException(409,"MFA not enabled")
            state.mfa_secret=None
            state.last_step=-1
            session.execute(delete(RecoveryCode).where(RecoveryCode.user_id==account.id))
            revoke(session,account.id)
        return {"reauthenticate":True}
    @router.post("/profile/delete",dependencies=[Depends(limited)])
    def delete_account(data:DeleteAccount,response:Response,user=Depends(auth.current_user)):
        from sqlalchemy import inspect,update
        from sqlalchemy.exc import IntegrityError
        from .teams import Team,TeamInvite
        no_cache(response)
        account_admission(user,"account-delete")
        try:
            with db.transaction() as session:
                uid=user["id"]
                # Serialize deletion with credential mutations and lock the owner row.
                session.execute(update(User).where(User.id==uid).values(email=User.email))
                account=confirm(session,uid,data)
                inspector=inspect(session.connection())
                if inspector.has_table(Team.__tablename__):
                    if session.scalar(select(Team.id).where(Team.owner_id==uid).limit(1)) is not None:
                        raise HTTPException(409,"Transfer or delete owned teams before deleting your account")
                if inspector.has_table(TeamInvite.__tablename__):
                    session.execute(delete(TeamInvite).where(TeamInvite.email==account.email.casefold()))
                revoke(session,uid)
                session.delete(account)
                session.flush()
        except IntegrityError:
            raise HTTPException(409,"Account has dependent records; contact your administrator") from None
        response.delete_cookie(auth.sessions.cookie,path="/")
        return {"deleted":True,"reauthenticate":True}
    return router

def verified_dependency(auth):
    def verified(user=Depends(auth.current_user)):
        with auth.db.transaction() as session:
            state=session.get(AccountState,user["id"])
            if not state or not state.verified:raise HTTPException(403,"Email verification required")
        return user
    return verified
,min_length=6,max_length=6)
class ProfileEmail(Confirm):
    email:str=Field(min_length=3,max_length=254,pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
class Change(Confirm):
    new_password:str=Field(min_length=12,max_length=256)
    password_confirmation:str=Field(min_length=12,max_length=256)

def fortify_router(auth,deliver,*,limiter,account_limiter=None,recent=None):
    """deliver(email,purpose,token) must securely enqueue mail, never log tokens."""
    router=APIRouter(prefix="/account",tags=["account"],route_class=AccountRoute)
    db=auth.db
    from .recent_auth import RecentAuthentication
    recent=RecentAuthentication(auth) if recent is None else recent
    auth.recent_auth=recent
    auth.recent_user=recent.dependency()
    account_limiter=limiter if account_limiter is None else account_limiter
    def allowed_reset(email):
        key=hashlib.sha256(email.casefold().encode()).hexdigest()
        return account_limiter.allow('account:reset:'+key) is True
    def admit(backend,key):
        if backend.allow(key) is True:
            return
        headers={}
        retry=getattr(backend,"retry_after",None)
        if callable(retry):
            seconds=retry(key)
            if type(seconds) is int and seconds>0:
                headers["Retry-After"]=str(seconds)
        raise HTTPException(429,"Too many attempts",headers=headers)
    def limited(request:Request):
        admit(limiter,"account:"+ (request.client.host if request.client else "unknown"))
    def account_admission(user,action):
        uid=user.get("id") if isinstance(user,dict) else None
        if type(uid) is not int or not 1<=uid<2**63:
            raise HTTPException(401,"Authentication required")
        admit(account_limiter,"account:"+action+":"+str(uid))
    def no_cache(response:Response):
        response.headers["Cache-Control"]="no-store"
    def revoke(session,uid):
        session.execute(delete(Token).where(Token.user_id==uid))
        session.execute(delete(BrowserSession).where(BrowserSession.user_id==uid))
        from .account_token_revocation import revoke_personal_tokens
        revoke_personal_tokens(session,uid)
    def confirm(session,uid,data):
        user=session.get(User,uid)
        try:valid=auth.hasher.verify(user.password_hash if user else auth.dummy,data.password)
        except (VerificationError,InvalidHashError):valid=False
        if not user or not valid or not auth.accounts.check_mfa(session,uid,data.otp,data.recovery_code):
            raise HTTPException(401,"Invalid credentials or verification code")
        return user
    @router.post("/password/confirm",dependencies=[Depends(limited)])
    def confirm_password(data:Confirm,request:Request,response:Response,user=Depends(auth.current_user)):
        no_cache(response)
        account_admission(user,"confirm")
        with db.transaction() as session:
            account=confirm(session,user["id"],data)
            proof=recent.issue(request,account)
        return {"confirmation_token":proof,"expires_in":recent.ttl}
    @router.get("/password/confirmation")
    def confirmation_status(request:Request,response:Response,user=Depends(auth.current_user)):
        no_cache(response)
        return recent.status(request,user)
    @router.post("/password/forgot",status_code=202,dependencies=[Depends(limited)])
    def forgot(data:Email,response:Response):
        no_cache(response)
        accepted={"message":"If eligible, instructions will be sent"}
        if not callable(deliver):raise HTTPException(503,"Mail delivery is not configured")
        if not allowed_reset(data.email): return accepted
        with db.transaction() as session:
            user=session.scalar(select(User).where(User.email==data.email.casefold()))
            identity=(user.id,user.email) if user else None
        if identity:
            token=auth.accounts.issue(identity[0],"reset-password",900)
            try: deliver(identity[1],"reset-password",token)
            except Exception: logging.getLogger(__name__).warning('Password recovery delivery failed')
        return accepted
    @router.post("/password/reset",dependencies=[Depends(limited)])
    def reset(data:Reset,response:Response):
        no_cache(response)
        if data.password!=data.password_confirmation:raise HTTPException(422,"Passwords do not match")
        try:auth.accounts.reset_password(data.token,data.password)
        except ValueError:raise HTTPException(400,"Invalid or expired action") from None
        return {"reauthenticate":True}
    @router.get("/status")
    def status(response:Response,user=Depends(auth.current_user)):
        no_cache(response)
        with db.transaction() as session:
            state=session.get(AccountState,user["id"])
            return {"verified":bool(state and state.verified),"mfa_enabled":bool(state and state.mfa_secret),"recovery_codes":RecoveryCodes.count(session,user["id"])}
    @router.post("/email/send",status_code=202,dependencies=[Depends(limited)])
    def send_verification(response:Response,user=Depends(auth.current_user)):
        no_cache(response)
        if not callable(deliver):raise HTTPException(503,"Mail delivery is not configured")
        if account_limiter.allow("account:verify-email:"+str(user["id"])) is not True:
            return {"message":"If eligible, instructions will be sent"}
        with db.transaction() as session:
            state=session.get(AccountState,user["id"])
            eligible=not state or not state.verified
        if eligible:
            token=auth.accounts.issue(user["id"],"verify-email",900)
            try:deliver(user["email"],"verify-email",token)
            except Exception:logging.getLogger(__name__).warning("Verification delivery failed")
        return {"message":"If eligible, instructions will be sent"}
    @router.post("/email/verify",dependencies=[Depends(limited)])
    def verify(data:Action,response:Response):
        no_cache(response)
        try:auth.accounts.verify_email(data.token)
        except ValueError:raise HTTPException(400,"Invalid or expired action") from None
        return {"verified":True}
    @router.post("/profile/email",dependencies=[Depends(limited)])
    def profile_email(data:ProfileEmail,response:Response,user=Depends(auth.current_user)):
        from sqlalchemy.exc import IntegrityError
        no_cache(response)
        account_admission(user,"profile-email")
        try:
            with db.transaction() as session:
                account=confirm(session,user["id"],data)
                email=data.email.casefold()
                if account.email==email:return {"email":email,"reauthenticate":False}
                account.email=email
                auth.accounts.state(session,account.id).verified=0
                session.execute(delete(AccountAction).where(AccountAction.user_id==account.id))
                revoke(session,account.id)
                session.flush()
        except IntegrityError:
            raise HTTPException(409,"Email unavailable") from None
        return {"email":email,"reauthenticate":True}
    @router.get("/sessions")
    def sessions(response:Response,user=Depends(auth.current_user)):
        no_cache(response)
        return {"active":auth.sessions.active_count(user["id"]),
                "expirations":auth.sessions.active_expirations(user["id"])}
    @router.post("/password/change",dependencies=[Depends(limited)])
    def change(data:Change,response:Response,user=Depends(auth.current_user)):
        no_cache(response)
        account_admission(user,"password-change")
        if data.new_password!=data.password_confirmation:raise HTTPException(422,"Passwords do not match")
        with db.transaction() as session:
            account=confirm(session,user["id"],data)
            account.password_hash=auth.hasher.hash(data.new_password)
            session.execute(delete(AccountAction).where(AccountAction.user_id==account.id,AccountAction.purpose=="reset-password"))
            revoke(session,account.id)
        return {"reauthenticate":True}
    @router.post("/sessions/revoke",dependencies=[Depends(limited)])
    def revoke_sessions(data:Confirm,response:Response,user=Depends(auth.current_user)):
        no_cache(response)
        account_admission(user,"session-revoke")
        with db.transaction() as session:
            account=confirm(session,user["id"],data)
            revoke(session,account.id)
        return {"reauthenticate":True}
    @router.post("/mfa/disable",dependencies=[Depends(limited)])
    def disable(data:Confirm,response:Response,user=Depends(auth.current_user)):
        no_cache(response)
        account_admission(user,"mfa-disable")
        with db.transaction() as session:
            account=confirm(session,user["id"],data)
            state=session.get(AccountState,account.id)
            if not state or not state.mfa_secret:raise HTTPException(409,"MFA not enabled")
            state.mfa_secret=None
            state.last_step=-1
            session.execute(delete(RecoveryCode).where(RecoveryCode.user_id==account.id))
            revoke(session,account.id)
        return {"reauthenticate":True}
    return router

def verified_dependency(auth):
    def verified(user=Depends(auth.current_user)):
        with auth.db.transaction() as session:
            state=session.get(AccountState,user["id"])
            if not state or not state.verified:raise HTTPException(403,"Email verification required")
        return user
    return verified
