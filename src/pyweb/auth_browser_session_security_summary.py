from fastapi import APIRouter,Depends,HTTPException,Response
from .accounts import AccountState
from .auth import User

def session_status_router(auth):
    router=APIRouter(prefix="/auth/session",tags=["auth"])
    @router.get("/security")
    def status(response:Response,uid=Depends(auth.sessions.current)):
        with auth.db.transaction() as s:
            if s.get(User,uid) is None:raise HTTPException(401,"Invalid session")
            row=s.get(AccountState,uid)
            result={"email_verified":bool(row and row.verified),"mfa_enabled":bool(row and row.mfa_secret)}
        response.headers["Cache-Control"]="no-store"
        return result
    return router

def validate_uid(uid):
    if type(uid) is not int or not 1<=uid<2**63:raise ValueError("Invalid user identity")
    return uid

def session_security_flags(row):
    return {"email_verified":bool(row and row.verified),"mfa_enabled":bool(row and row.mfa_secret)}

def load_session_security(auth,uid):
    validate_uid(uid)
    with auth.db.transaction() as s:
        if s.get(User,uid) is None:raise HTTPException(401,"Invalid session")
        return session_security_flags(s.get(AccountState,uid))

def session_configuration(sessions):
    if type(sessions.secure) is not bool or type(sessions.ttl) is not int or not 1<=sessions.ttl<=31536000:raise ValueError("Invalid session configuration")
    return {"secure_cookie":sessions.secure,"configured_ttl":sessions.ttl}

def validate_session_policy(max_ttl,require_mfa,require_verified):
    if type(max_ttl) is not int or not 1<=max_ttl<=31536000 or type(require_mfa) is not bool or type(require_verified) is not bool:raise ValueError("Invalid session policy")
    return max_ttl,require_mfa,require_verified

def session_policy_gaps(flags,configuration,*,max_ttl=3600,require_mfa=True,require_verified=True):
    validate_session_policy(max_ttl,require_mfa,require_verified)
    gaps=[]
    if configuration.get("secure_cookie") is not True:gaps.append("secure_cookie")
    if configuration["configured_ttl"]>max_ttl:gaps.append("configured_ttl")
    if require_mfa and flags.get("mfa_enabled") is not True:gaps.append("mfa_enabled")
    if require_verified and flags.get("email_verified") is not True:gaps.append("email_verified")
    return tuple(gaps)

def session_posture(auth,uid,**policy):
    flags=load_session_security(auth,uid);config=session_configuration(auth.sessions)
    gaps=session_policy_gaps(flags,config,**policy)
    return {**flags,**config,"missing":list(gaps),"meets_policy":not gaps}

def require_session_posture(auth,uid,**policy):
    report=session_posture(auth,uid,**policy)
    if not report["meets_policy"]:raise HTTPException(403,"Session security policy unmet")
    return report

def session_posture_dependency(auth,*,max_ttl=3600,require_mfa=True,require_verified=True):
    validate_session_policy(max_ttl,require_mfa,require_verified)
    def dependency(uid=Depends(auth.sessions.current)):
        require_session_posture(auth,uid,max_ttl=max_ttl,require_mfa=require_mfa,require_verified=require_verified)
        return uid
    return dependency

def session_posture_router(auth,*,max_ttl=3600,require_mfa=True,require_verified=True):
    validate_session_policy(max_ttl,require_mfa,require_verified)
    router=APIRouter(prefix="/auth/session",tags=["auth"])
    @router.get("/posture")
    def posture(response:Response,uid=Depends(auth.sessions.current)):
        response.headers["Cache-Control"]="no-store"
        return session_posture(auth,uid,max_ttl=max_ttl,require_mfa=require_mfa,require_verified=require_verified)
    return router
