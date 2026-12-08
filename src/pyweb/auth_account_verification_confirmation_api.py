from fastapi import APIRouter,HTTPException,Response,Request
from pydantic import BaseModel,Field
class VerificationInput(BaseModel):
    token:str=Field(min_length=32,max_length=128)
def verification_router(auth):
    router=APIRouter(prefix="/auth/email",tags=["auth"])
    @router.post("/verify")
    def verify(data:VerificationInput,request:Request,response:Response):
        if not auth.limiter.allow("verify:"+ (request.client.host if request.client else "unknown")):raise HTTPException(429,"Too many attempts")
        try:auth.accounts.verify_email(data.token)
        except ValueError:raise HTTPException(400,"Invalid or expired token") from None
        response.headers["Cache-Control"]="no-store"
        return {"verified":True}
    return router
