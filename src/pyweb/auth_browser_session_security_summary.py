from fastapi import APIRouter,Depends,HTTPException,Response
from .accounts import AccountState
from .auth import User
from .security import BrowserSession
from sqlalchemy import select,func
import time

def session_status_router(auth,*,include_session_count=False,clock=time.time):
    if type(include_session_count) is not bool or not callable(clock):raise ValueError("Invalid session summary policy")
    router=APIRouter(prefix="/auth/session",tags=["auth"])
    @router.get("/security")
    def status(response:Response,uid=Depends(auth.sessions.current)):
        with auth.db.transaction() as s:
            if s.get(User,uid) is None:raise HTTPException(401,"Invalid session")
            row=s.get(AccountState,uid)
            result={"email_verified":bool(row and row.verified),"mfa_enabled":bool(row and row.mfa_secret)}
            if include_session_count:
                stamp=clock()
                if type(stamp) not in (int,float) or not 0<=stamp<2**63:raise ValueError("Invalid clock")
                result["active_sessions"]=s.scalar(select(func.count()).select_from(BrowserSession).where(BrowserSession.user_id==uid,BrowserSession.expires>int(stamp)))
        response.headers["Cache-Control"]="no-store"
        response.headers["Pragma"]="no-cache"
        response.headers["Vary"]="Cookie"
        return result
    return router

def security_flags(row):
    return {"email_verified":bool(row and row.verified),"mfa_enabled":bool(row and row.mfa_secret)}

def read_session_security(auth,uid):
    if type(uid) is not int or not 1<=uid<2**63:raise HTTPException(401,"Invalid session")
    with auth.db.transaction() as s:
        if s.get(User,uid) is None:raise HTTPException(401,"Invalid session")
        return security_flags(s.get(AccountState,uid))

def validate_policy(email,mfa):
    if type(email) is not bool or type(mfa) is not bool:raise ValueError("Invalid session policy")
    return email,mfa

def missing_security(status,*,email=True,mfa=False):
    validate_policy(email,mfa)
    return tuple(k for k,r in (("email_verified",email),("mfa_enabled",mfa)) if r and status[k] is not True)

def require_security(status,**policy):
    if missing_security(status,**policy):raise HTTPException(403,"Session security requirements not met",headers={"Cache-Control":"no-store","Vary":"Cookie"})
    return status

def security_report(status,**policy):
    missing=missing_security(status,**policy)
    return {"satisfied":not missing,"missing":missing}

def session_security_dependency(auth,*,email=True,mfa=False):
    validate_policy(email,mfa)
    def check(uid=Depends(auth.sessions.current)):
        require_security(read_session_security(auth,uid),email=email,mfa=mfa)
        return uid
    return check

def verified_session_dependency(auth):
    return session_security_dependency(auth,email=True,mfa=False)

def mfa_session_dependency(auth):
    return session_security_dependency(auth,email=True,mfa=True)

def policy_status_router(auth,*,email=True,mfa=False):
    validate_policy(email,mfa)
    router=APIRouter(prefix="/auth/session",tags=["auth"])
    @router.get("/security/policy")
    def report(response:Response,uid=Depends(auth.sessions.current)):
        response.headers["Cache-Control"]="no-store"
        return security_report(read_session_security(auth,uid),email=email,mfa=mfa)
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
    ttl=configuration.get("configured_ttl")
    if type(ttl) is not int or not 1<=ttl<=max_ttl:gaps.append("configured_ttl")
    if require_mfa and flags.get("mfa_enabled") is not True:gaps.append("mfa_enabled")
    if require_verified and flags.get("email_verified") is not True:gaps.append("email_verified")
    return tuple(gaps)

def session_posture(auth,uid,**policy):
    flags=load_session_security(auth,uid);config=session_configuration(auth.sessions)
    gaps=session_policy_gaps(flags,config,**policy)
    return {**flags,**config,"missing":list(gaps),"meets_policy":not gaps}

def require_session_posture(auth,uid,**policy):
    report=session_posture(auth,uid,**policy)
    if not report["meets_policy"]:raise HTTPException(403,"Session security policy unmet",headers={"Cache-Control":"no-store","Vary":"Cookie"})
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
        response.headers["Pragma"]="no-cache"
        response.headers["Vary"]="Cookie"
        return session_posture(auth,uid,max_ttl=max_ttl,require_mfa=require_mfa,require_verified=require_verified)
    return router
