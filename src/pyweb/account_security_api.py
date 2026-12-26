"""Owner-scoped account security and pending action management."""
import time
import hashlib,hmac,json
from typing import Literal
from fastapi import APIRouter,Depends,HTTPException,Query,Request
from pydantic import BaseModel,ConfigDict,Field
from sqlalchemy import select,func,delete,case,update
from .accounts import AccountAction,AccountState
from .auth import Token,User
from .security import BrowserSession
from .recovery import RecoveryCodes
from .fortify import AccountRoute

Purpose=Literal["reset-password","verify-email","mfa-enroll"]
PURPOSES=("reset-password","verify-email","mfa-enroll")
class Cancel(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    purposes:list[Purpose]=Field(min_length=1,max_length=3)
    confirmed:bool
class Prune(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    limit:int=Field(default=100,ge=1,le=500)

class ConditionalCancel(Cancel):
    expected:dict[Purpose,int]

class ScopedPrune(Prune):
    purposes:list[Purpose]=Field(min_length=1,max_length=3)
    confirmed:bool

class ActionReview(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    purposes:list[Purpose]=Field(min_length=1,max_length=3)

class ReviewedCancel(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    review:str=Field(min_length=1,max_length=4096)
    confirmed:bool

def account_security_router(auth):
    current=getattr(auth,"current_user",None);recent=getattr(auth,"recent_user",None)
    if not callable(current) or not callable(recent):
        raise ValueError("Install Fortify before account security management")
    router=APIRouter(prefix="/account/security",route_class=AccountRoute)
    def uid(user):
        value=user.get("id") if isinstance(user,dict) else None
        if type(value) is not int or not 1<=value<2**63:raise HTTPException(401,"Authentication required")
        return value
    def lock(s,identity):
        if s.execute(update(User).where(User.id==identity).values(email=User.email)).rowcount!=1:
            raise HTTPException(401,"Account unavailable")
    def counts(s,identity,now):
        rows=s.execute(select(AccountAction.purpose,func.count(),func.sum(case((AccountAction.expires>now,1),else_=0))).where(AccountAction.user_id==identity).group_by(AccountAction.purpose)).all()
        result={purpose:{"pending":0,"expired":0} for purpose in PURPOSES}
        for purpose,total,pending in rows:
            if purpose in result:result[purpose]={"pending":pending,"expired":total-pending}
        return result
    def credential_summary(s,identity,now):
        result={}
        for name,model in (("bearer_tokens",Token),("browser_sessions",BrowserSession)):
            total,active=s.execute(select(func.count(),func.coalesce(func.sum(case((model.expires>now,1),else_=0)),0)).where(model.user_id==identity)).one()
            result[name]={"active":active,"expired":total-active}
        return result
    @router.get("/overview")
    def overview(user=Depends(current)):
        identity=uid(user);now=int(time.time())
        with auth.db.transaction() as s:
            state=s.get(AccountState,identity)
            enabled=bool(state and state.mfa_secret)
            recovery=RecoveryCodes.count(s,identity) if enabled else 0
            return {"email_verified":bool(state and state.verified),"mfa_enabled":enabled,"recovery_codes_remaining":recovery,
                    "recovery_status":"not_enrolled" if not enabled else "exhausted" if not recovery else "low" if recovery<2 else "ready",
                    "actions":counts(s,identity,now),**credential_summary(s,identity,now)}
    @router.get("/actions/counts")
    def action_counts(user=Depends(current)):
        with auth.db.transaction() as s:return counts(s,uid(user),int(time.time()))
    @router.get("/actions/prune-preview")
    def prune_preview(purpose:Purpose,limit:int=Query(100,ge=1,le=500),user=Depends(current)):
        identity=uid(user);now=int(time.time())
        with auth.db.transaction() as s:
            total=s.scalar(select(func.count()).select_from(AccountAction).where(AccountAction.user_id==identity,AccountAction.purpose==purpose,AccountAction.expires<=now))
            return {"purpose":purpose,"total":total,"selected":min(total,limit),"more":total>limit}

    # The existing count-based API remains available for custom auth adapters.
    # Fortify installations additionally bind reviews to exact pending records.
    proof_service=getattr(auth,"recent_auth",None)
    if proof_service is not None:
        domain="account-action-cancellation-review"
        def review_rows(s,identity,purposes,now):
            rows=s.execute(select(AccountAction.digest,AccountAction.purpose,AccountAction.expires)
                .where(AccountAction.user_id==identity,AccountAction.purpose.in_(purposes),AccountAction.expires>now)
                .order_by(AccountAction.digest).limit(501)).all()
            if len(rows)>500:raise HTTPException(409,"Too many pending actions for exact review")
            payload=[list(row) for row in rows]
            fingerprint=hmac.new(proof_service.signer.key,
                b"action-review-v1:"+json.dumps(payload,separators=(",",":")).encode(),hashlib.sha256).hexdigest()
            return rows,fingerprint

        @router.post("/actions/review")
        def review(data:ActionReview,request:Request,user=Depends(current)):
            identity=uid(user)
            if len(set(data.purposes))!=len(data.purposes):raise HTTPException(422,"Duplicate purposes")
            purposes=sorted(data.purposes)
            with auth.db.transaction() as s:
                lock(s,identity)
                account=s.get(User,identity)
                rows,fingerprint=review_rows(s,identity,purposes,int(time.time()))
                counts_by_purpose={purpose:0 for purpose in purposes}
                for row in rows:counts_by_purpose[row[1]]+=1
                token=proof_service.signer.sign_for(domain,{"uid":identity,"binding":proof_service.binding(request),
                    "version":proof_service.version(account),"purposes":purposes,"fingerprint":fingerprint,"count":len(rows)},ttl=120)
            return {"review":token,"expires_in":120,"counts":counts_by_purpose,"total":len(rows)}

        @router.post("/actions/cancel-reviewed")
        def cancel_reviewed(data:ReviewedCancel,request:Request,user=Depends(recent)):
            identity=uid(user)
            if data.confirmed is not True:raise HTTPException(403,"Confirmation required")
            try:
                claims=proof_service.signer.verify_object(domain,data.review)
                if set(claims)!={"uid","binding","version","purposes","fingerprint","count"} or type(claims["uid"]) is not int or claims["uid"]!=identity or claims["binding"]!=proof_service.binding(request):
                    raise ValueError("Invalid review")
                purposes=claims["purposes"]
                if not isinstance(purposes,list) or not 1<=len(purposes)<=3 or any(p not in PURPOSES for p in purposes) or purposes!=sorted(set(purposes)):
                    raise ValueError("Invalid review")
                if type(claims["count"]) is not int or not 0<=claims["count"]<=500 or not isinstance(claims["fingerprint"],str):
                    raise ValueError("Invalid review")
            except (ValueError,TypeError,KeyError):
                raise HTTPException(422,"Invalid or expired action review") from None
            with auth.db.transaction() as s:
                lock(s,identity)
                account=s.get(User,identity);now=int(time.time())
                if claims["version"]!=proof_service.version(account):raise HTTPException(409,"Account security changed")
                rows,fingerprint=review_rows(s,identity,purposes,now)
                if len(rows)!=claims["count"] or not hmac.compare_digest(claims["fingerprint"],fingerprint):
                    raise HTTPException(409,"Action inventory changed")
                removed=s.execute(delete(AccountAction).where(AccountAction.user_id==identity,
                    AccountAction.digest.in_([row[0] for row in rows]),AccountAction.purpose.in_(purposes),AccountAction.expires>now)).rowcount if rows else 0
                if removed!=len(rows):raise HTTPException(409,"Action inventory changed")
                return {"cancelled":removed}

    @router.get("/actions/{purpose}")
    def actions(purpose:Purpose,limit:int=Query(50,ge=1,le=100),state:Literal["pending","expired"]="pending",user=Depends(current)):
        identity=uid(user);now=int(time.time())
        stmt=select(AccountAction.expires).where(AccountAction.user_id==identity,AccountAction.purpose==purpose)
        stmt=stmt.where(AccountAction.expires>now if state=="pending" else AccountAction.expires<=now)
        with auth.db.transaction() as s:
            rows=list(s.scalars(stmt.order_by(AccountAction.expires).limit(limit+1)))
        return {"purpose":purpose,"state":state,"expirations":rows[:limit],"truncated":len(rows)>limit}
    @router.post("/actions/cancel")
    def cancel(data:Cancel,user=Depends(recent)):
        identity=uid(user)
        if data.confirmed is not True:raise HTTPException(403,"Confirmation required")
        if len(set(data.purposes))!=len(data.purposes):raise HTTPException(422,"Duplicate purposes")
        with auth.db.transaction() as s:
            lock(s,identity)
            removed=s.execute(delete(AccountAction).where(AccountAction.user_id==identity,AccountAction.purpose.in_(data.purposes),AccountAction.expires>int(time.time()))).rowcount
        return {"cancelled":removed}
    @router.post("/actions/prune")
    def prune(data:Prune,user=Depends(recent)):
        identity=uid(user);now=int(time.time())
        with auth.db.transaction() as s:
            lock(s,identity)
            keys=list(s.scalars(select(AccountAction.digest).where(AccountAction.user_id==identity,AccountAction.expires<=now).order_by(AccountAction.digest).limit(data.limit+1)))
            removed=s.execute(delete(AccountAction).where(AccountAction.user_id==identity,AccountAction.digest.in_(keys[:data.limit]),AccountAction.expires<=now)).rowcount if keys else 0
        return {"removed":removed,"more":len(keys)>data.limit}
    @router.post("/actions/cancel-conditional")
    def conditional_cancel(data:ConditionalCancel,user=Depends(recent)):
        identity=uid(user)
        if data.confirmed is not True:raise HTTPException(403,"Confirmation required")
        if len(set(data.purposes))!=len(data.purposes) or set(data.expected)!=set(data.purposes) or any(type(v) is not int or not 0<=v<2**63 for v in data.expected.values()):
            raise HTTPException(422,"Invalid expected counts")
        with auth.db.transaction() as s:
            lock(s,identity);now=int(time.time())
            actual=counts(s,identity,now)
            if any(actual[p]["pending"]!=data.expected[p] for p in data.purposes):
                raise HTTPException(409,"Action inventory changed")
            removed=s.execute(delete(AccountAction).where(AccountAction.user_id==identity,AccountAction.purpose.in_(data.purposes),AccountAction.expires>now)).rowcount
            return {"cancelled":removed}

    @router.post("/actions/prune-scoped")
    def prune_scoped(data:ScopedPrune,user=Depends(recent)):
        identity=uid(user)
        if data.confirmed is not True:raise HTTPException(403,"Confirmation required")
        if len(set(data.purposes))!=len(data.purposes):raise HTTPException(422,"Duplicate purposes")
        with auth.db.transaction() as s:
            lock(s,identity);now=int(time.time())
            scope=(AccountAction.user_id==identity,AccountAction.purpose.in_(data.purposes),AccountAction.expires<=now)
            keys=list(s.scalars(select(AccountAction.digest).where(*scope).order_by(AccountAction.expires,AccountAction.digest).limit(data.limit+1)))
            removed=s.execute(delete(AccountAction).where(*scope,AccountAction.digest.in_(keys[:data.limit]))).rowcount if keys else 0
            if removed!=min(len(keys),data.limit):raise HTTPException(409,"Action inventory changed")
            return {"removed":removed,"more":len(keys)>data.limit}

    @router.get("/credentials")
    def credentials(user=Depends(current)):
        with auth.db.transaction() as s:return credential_summary(s,uid(user),int(time.time()))
    return router

def install_account_security(app,auth,*,prefix="/api"):
    if getattr(app.state,"mss_account_security_installed",False):return False
    app.include_router(account_security_router(auth),prefix=prefix)
    app.state.mss_account_security_installed=True
    return True
