from fastapi import APIRouter,Request,Response,HTTPException
from pydantic import BaseModel,Field
from .auth import User
class RecoveryRequest(BaseModel):
    email:str=Field(min_length=3,max_length=254)
def recovery_router(auth,deliver):
    if not callable(deliver):raise TypeError("Delivery adapter required")
    router=APIRouter(prefix="/auth/password",tags=["auth"])
    @router.post("/forgot",status_code=202)
    def forgot(data:RecoveryRequest,request:Request,response:Response):
        host=request.client.host if request.client else "unknown"
        if not auth.limiter.allow("recovery:"+host):raise HTTPException(429,"Too many attempts")
        with auth.db.transaction() as s:
            user=User.query(s).where("email",data.email.casefold()).first()
            account=(user.id,user.email) if user else None
        if account:
            token=auth.accounts.issue(account[0],"reset-password")
            try:deliver(account[1],token)
            except Exception:pass
        response.headers["Cache-Control"]="no-store"
        return {"accepted":True}
    return router
