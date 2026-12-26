from fastapi import APIRouter,Request,Response,HTTPException
from pydantic import BaseModel,Field
from .http_json_body_strict import strict_json_fields
from .orm_tools import sync_call
from starlette.concurrency import run_in_threadpool
class RecoveryRequest(BaseModel):
    email:str=Field(min_length=3,max_length=254)
def recovery_router(auth,deliver):
    if not callable(deliver):raise TypeError("Delivery adapter required")
    router=APIRouter(prefix="/auth/password",tags=["auth"])
    @router.post("/forgot",status_code=202,openapi_extra={"requestBody":{"required":True,"content":{"application/json":{"schema":{"type":"object","required":["email"],"additionalProperties":False,"properties":{"email":{"type":"string","minLength":3,"maxLength":254}}}}}}})
    async def forgot(request:Request,response:Response):
        private={"Cache-Control":"no-store"}
        host=request.client.host if request.client else "unknown"
        try:allowed=await run_in_threadpool(sync_call,auth.limiter.allow,"recovery:"+host)
        except Exception:raise HTTPException(503,"Recovery unavailable",headers=private) from None
        if allowed is not True:raise HTTPException(429,"Too many attempts",headers=private)
        data=await strict_json_fields(request,required=("email",),allowed=("email",),max_bytes=4096,max_messages=128,timeout=10,max_depth=2,max_nodes=8)
        email=data["email"]
        if not isinstance(email,str) or not 3<=len(email)<=254 or any(ord(c)<32 or ord(c)==127 for c in email):
            raise HTTPException(422,"Invalid recovery request",headers=private)
        def issue():
            issued=sync_call(auth.accounts.issue_reset_for_email,email)
            if issued:
                try:sync_call(deliver,*issued)
                except Exception:pass
        await run_in_threadpool(issue)
        response.headers.update(private)
        return {"accepted":True}
    return router
