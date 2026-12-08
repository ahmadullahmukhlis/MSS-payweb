from fastapi import APIRouter,HTTPException,Request,Response
from pydantic import BaseModel,Field
class ResetInput(BaseModel):
    token:str=Field(min_length=32,max_length=128)
    password:str=Field(min_length=15,max_length=256)
def reset_router(auth):
    router=APIRouter(prefix="/auth/password",tags=["auth"])
    @router.post("/reset")
    def reset(data:ResetInput,request:Request,response:Response):
        if not auth.limiter.allow("reset:"+ (request.client.host if request.client else "unknown")):raise HTTPException(429,"Too many attempts")
        try:auth.accounts.reset_password(data.token,data.password)
        except ValueError:raise HTTPException(400,"Invalid or expired recovery token") from None
        response.headers["Cache-Control"]="no-store"
        return {"reset":True}
    return router
