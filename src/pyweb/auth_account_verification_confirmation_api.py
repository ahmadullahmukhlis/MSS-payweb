from fastapi import APIRouter,HTTPException,Response,Request
from pydantic import BaseModel,Field
from .http_json_body_strict import strict_json_fields
from .orm_tools import sync_call
from starlette.concurrency import run_in_threadpool
import re
class VerificationInput(BaseModel):
    token:str=Field(min_length=32,max_length=128)
def verification_router(auth):
    router=APIRouter(prefix="/auth/email",tags=["auth"])
    @router.post("/verify",openapi_extra={"requestBody":{"required":True,"content":{"application/json":{"schema":{"type":"object","required":["token"],"additionalProperties":False,"properties":{"token":{"type":"string","writeOnly":True,"minLength":32,"maxLength":128}}}}}}})
    async def verify(request:Request,response:Response):
        private={"Cache-Control":"no-store"}
        host=request.client.host if request.client else "unknown"
        try:allowed=await run_in_threadpool(sync_call,auth.limiter.allow,"verify:"+host)
        except Exception:raise HTTPException(503,"Verification unavailable",headers=private) from None
        if allowed is not True:raise HTTPException(429,"Too many attempts",headers=private)
        data=await strict_json_fields(request,required=("token",),allowed=("token",),max_bytes=2048,max_messages=128,timeout=10,max_depth=2,max_nodes=8)
        token=data["token"]
        if not isinstance(token,str) or not re.fullmatch(r"[A-Za-z0-9_-]{32,128}",token):
            raise HTTPException(422,"Invalid verification credentials",headers=private)
        try:await run_in_threadpool(sync_call,auth.accounts.verify_email,token)
        except ValueError:raise HTTPException(400,"Invalid or expired token",headers=private) from None
        response.headers.update(private)
        return {"verified":True}
    return router
