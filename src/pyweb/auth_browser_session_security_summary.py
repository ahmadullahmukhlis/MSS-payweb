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
