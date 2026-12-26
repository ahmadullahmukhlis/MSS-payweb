"""Password reset endpoint with bounded, non-echoing credential validation."""
from fastapi import APIRouter,HTTPException,Request,Response
from pydantic import BaseModel,Field
from starlette.concurrency import run_in_threadpool
from .http_json_body_strict import strict_json_fields
from .auth_password_input_policy import PasswordPolicy
from .orm_tools import sync_call
import re

PRIVATE={"Cache-Control":"no-store"}

class ResetInput(BaseModel):
    token:str=Field(min_length=32,max_length=128)
    password:str=Field(min_length=15,max_length=256)

def reset_router(auth,*,policy=None,blocklist=None,require_confirmation=False):
    policy=PasswordPolicy() if policy is None else policy
    if not isinstance(policy,PasswordPolicy) or type(require_confirmation) is not bool:
        raise ValueError("Invalid reset policy")
    if blocklist is not None and not callable(blocklist):
        raise TypeError("Expected blocklist callback")
    router=APIRouter(prefix="/auth/password",tags=["auth"])
    fields=("token","password","confirmation") if require_confirmation else ("token","password")
    schema={"type":"object","required":list(fields),"additionalProperties":False,
            "properties":{name:{"type":"string","writeOnly":True,
                                "format":"password" if name!="token" else "string"} for name in fields}}
    @router.post("/reset",openapi_extra={"requestBody":{"required":True,"content":{
        "application/json":{"schema":schema}}}})
    async def reset(request:Request,response:Response):
        host=request.client.host if request.client else "unknown"
        try:
            allowed=await run_in_threadpool(sync_call,auth.limiter.allow,"reset:"+host)
        except Exception:
            raise HTTPException(503,"Recovery unavailable",headers=PRIVATE) from None
        if allowed is not True:
            raise HTTPException(429,"Too many attempts",headers=PRIVATE)
        data=await strict_json_fields(request,required=fields,allowed=fields,max_bytes=8192,
                                      max_messages=256,timeout=10,max_depth=2,max_nodes=8)
        def apply():
            token,password=data["token"],data["password"]
            if (not isinstance(token,str) or not re.fullmatch(r"[A-Za-z0-9_-]{32,128}",token)
                    or not isinstance(password,str) or not 15<=len(password)<=256):
                raise HTTPException(422,"Invalid recovery credentials",headers=PRIVATE)
            try:
                if require_confirmation:
                    policy.confirm(password,data["confirmation"],blocklist=blocklist)
                else:
                    policy.validate(password,blocklist=blocklist)
            except ValueError:
                raise HTTPException(422,"Password does not meet policy",headers=PRIVATE) from None
            try:sync_call(auth.accounts.reset_password,token,password)
            except ValueError:
                raise HTTPException(400,"Invalid or expired recovery token",headers=PRIVATE) from None
        await run_in_threadpool(apply)
        response.headers.update(PRIVATE)
        return {"reset":True}
    return router
