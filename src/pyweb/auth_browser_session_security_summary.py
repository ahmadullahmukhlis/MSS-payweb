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
    if missing_security(status,**policy):raise HTTPException(403,"Session security requirements not met")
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
