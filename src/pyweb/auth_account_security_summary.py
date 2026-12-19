from fastapi import APIRouter,Depends,Response
from .accounts import AccountState
from .social import SocialIdentity
from sqlalchemy import select

def security_summary_router(auth):
    router=APIRouter(prefix="/auth",tags=["auth"])
    @router.get("/security/summary")
    def summary(response:Response,user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            state=s.get(AccountState,user["id"])
            providers=list(s.scalars(select(SocialIdentity.provider).where(SocialIdentity.user_id==user["id"]).order_by(SocialIdentity.provider)))
        response.headers["Cache-Control"]="no-store"
        return {"email_verified":bool(state and state.verified),"mfa_enabled":bool(state and state.mfa_secret),"social_providers":providers}
    return router

def validate_account_id(uid):
    if type(uid) is not int or not 1<=uid<2**63:raise ValueError("Invalid account identity")
    return uid

def security_flags(state):
    return {"email_verified":bool(state and state.verified),"mfa_enabled":bool(state and state.mfa_secret)}

def provider_inventory(rows,*,limit=32):
    from itertools import islice
    if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid inventory limit")
    rows=tuple(islice(rows,limit+1))
    if len(rows)>limit or any(not isinstance(n,str) or not 1<=len(n)<=32 for n in rows):raise ValueError("Invalid provider inventory")
    return tuple(sorted(set(rows)))

def load_security_summary(auth,uid):
    uid=validate_account_id(uid)
    with auth.db.transaction() as s:
        state=security_flags(s.get(AccountState,uid))
        providers=provider_inventory(s.scalars(select(SocialIdentity.provider).where(SocialIdentity.user_id==uid).order_by(SocialIdentity.provider).limit(33)))
    return {**state,"social_providers":list(providers)}

def validate_requirements(*,email=True,mfa=True):
    if type(email) is not bool or type(mfa) is not bool:raise ValueError("Invalid requirements")
    return {"email_verified":email,"mfa_enabled":mfa}

def missing_controls(summary,**requirements):
    required=validate_requirements(**requirements)
    return tuple(k for k,v in required.items() if v and summary.get(k) is not True)

def posture_report(summary,**requirements):
    missing=missing_controls(summary,**requirements)
    return {"email_verified":summary.get("email_verified") is True,"mfa_enabled":summary.get("mfa_enabled") is True,"linked_provider_count":len(provider_inventory(summary["social_providers"])),"missing":list(missing),"meets_policy":not missing}

def require_posture(summary,**requirements):
    report=posture_report(summary,**requirements)
    if not report["meets_policy"]:raise PermissionError("Account security requirements unmet")
    return report

def authorized_posture(auth,uid,*,actor,authorize,**requirements):
    validate_account_id(uid)
    if actor is None or not callable(authorize) or authorize(actor,uid) is not True:raise PermissionError("Account unavailable")
    return posture_report(load_security_summary(auth,uid),**requirements)

def posture_router(auth,**requirements):
    validate_requirements(**requirements)
    router=APIRouter(prefix="/auth",tags=["auth"])
    @router.get("/security/posture")
    def posture(response:Response,user=Depends(auth.current_user)):
        response.headers["Cache-Control"]="no-store"
        return posture_report(load_security_summary(auth,user["id"]),**requirements)
    return router
