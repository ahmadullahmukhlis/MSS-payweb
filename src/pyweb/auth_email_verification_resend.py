from fastapi import APIRouter,Depends,HTTPException,Response,Request
from .accounts import AccountState
from .auth import User
def resend_router(auth,deliver):
    if not callable(deliver):raise TypeError("Delivery callback required")
    router=APIRouter(prefix="/auth/email",tags=["auth"])
    @router.post("/resend",status_code=202)
    def resend(request:Request,response:Response,user=Depends(auth.current_user)):
        uid=user["id"]
        if not auth.limiter.allow("verification-resend:"+str(uid)):raise HTTPException(429,"Too many attempts")
        with auth.db.transaction() as s:
            state=s.get(AccountState,uid)
            account=s.get(User,uid)
            if account is None:raise HTTPException(401,"Invalid account")
            email=account.email
            verified=bool(state and state.verified)
        if not verified:
            token=auth.accounts.issue(uid,"verify-email")
            deliver(email,token)
        response.headers["Cache-Control"]="no-store"
        return {"accepted":True}
    return router
