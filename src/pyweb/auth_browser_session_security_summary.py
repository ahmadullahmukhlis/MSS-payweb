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
