from fastapi import Depends,HTTPException
from pydantic import BaseModel,Field,ConfigDict
from argon2.exceptions import VerificationError,InvalidHashError
from .auth import User
class Confirmation(BaseModel):
    model_config=ConfigDict(extra="forbid",hide_input_in_errors=True)
    password:str=Field(min_length=1,max_length=256,strict=True,repr=False)
def confirm_password(auth, *, limiter=None):
    """Use the same strict verification path as the explicit confirmation service."""
    return confirmation_dependency(auth, limiter=limiter)

def confirmation_identity(user):
    if not isinstance(user,dict) or type(user.get("id")) is not int or not 1<=user["id"]<2**63:raise HTTPException(401,"Invalid identity",headers={"Cache-Control":"no-store"})
    return user["id"]

def confirmation_rate_key(uid,namespace='confirm-password'):
    import re
    if type(uid) is not int or not 1<=uid<2**63 or not isinstance(namespace,str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}",namespace):raise ValueError("Invalid confirmation key")
    return f"{namespace}:{uid}"

def confirmation_rate_require(limiter,uid,namespace='confirm-password'):
    key=confirmation_rate_key(uid,namespace)
    from .orm_tools import sync_call
    try:allowed=sync_call(limiter.allow,key)
    except Exception:raise HTTPException(503,"Confirmation unavailable",headers={"Cache-Control":"no-store"}) from None
    if allowed is not True:raise HTTPException(429,"Too many attempts",headers={"Cache-Control":"no-store"})
    return uid

def confirmation_password_value(data):
    if not isinstance(data,Confirmation):raise TypeError("Expected confirmation")
    if not isinstance(data.password,str):raise HTTPException(422,"Invalid confirmation",headers={"Cache-Control":"no-store"})
    try:encoded=data.password.encode("utf-8")
    except UnicodeError:raise HTTPException(422,"Invalid confirmation",headers={"Cache-Control":"no-store"}) from None
    if not 1<=len(data.password)<=256 or not 1<=len(encoded)<=1024:raise HTTPException(422,"Invalid confirmation",headers={"Cache-Control":"no-store"})
    return data.password

def confirmation_verify(auth,uid,password):
    confirmation_rate_key(uid)
    if not isinstance(password,str) or not 1<=len(password)<=256:
        raise HTTPException(422,"Invalid confirmation",headers={"Cache-Control":"no-store"})
    try:password.encode("utf-8")
    except UnicodeError:raise HTTPException(422,"Invalid confirmation",headers={"Cache-Control":"no-store"}) from None
    from .orm_tools import sync_call
    try:
        with auth.db.transaction() as s:
            row=s.get(User,uid)
            try:valid=sync_call(auth.hasher.verify,row.password_hash if row is not None else auth.dummy,password)
            except (VerificationError,InvalidHashError):valid=False
    except Exception:raise HTTPException(503,"Confirmation unavailable",headers={"Cache-Control":"no-store"}) from None
    if row is None or valid is not True:raise HTTPException(403,"Password confirmation failed",headers={"Cache-Control":"no-store"})
    return uid

def confirmation_execute(auth,user,data,*,limiter=None,namespace='confirm-password'):
    uid=confirmation_identity(user)
    password=confirmation_password_value(data)
    confirmation_rate_require(auth.limiter if limiter is None else limiter,uid,namespace)
    confirmation_verify(auth,uid,password)
    return user

def confirmation_authorized(auth,user,data,authorize,**options):
    from .orm_tools import sync_call
    confirmation_identity(user)
    if not callable(authorize):raise HTTPException(403,"Forbidden",headers={"Cache-Control":"no-store"})
    try:decision=sync_call(authorize,user)
    except Exception:raise HTTPException(503,"Confirmation unavailable",headers={"Cache-Control":"no-store"}) from None
    if decision is not True:raise HTTPException(403,"Forbidden",headers={"Cache-Control":"no-store"})
    return confirmation_execute(auth,user,data,**options)

def confirmation_dependency(auth,*,limiter=None,namespace='confirm-password'):
    limiter=auth.limiter if limiter is None else limiter
    if not callable(getattr(limiter,"allow",None)):raise TypeError("Password confirmation limiter required")
    confirmation_rate_key(1,namespace)
    def dependency(data:Confirmation,user=Depends(auth.current_user)):
        return confirmation_execute(auth,user,data,limiter=limiter,namespace=namespace)
    return dependency

def confirmation_policy_dependency(auth,authorize,*,limiter=None,namespace="confirm-password"):
    if not callable(authorize):raise TypeError("Expected policy")
    limiter=auth.limiter if limiter is None else limiter
    if not callable(getattr(limiter,"allow",None)):raise TypeError("Password confirmation limiter required")
    confirmation_rate_key(1,namespace)
    def dependency(data:Confirmation,user=Depends(auth.current_user)):
        return confirmation_authorized(auth,user,data,authorize,limiter=limiter,namespace=namespace)
    return dependency

def confirmation_private_response(user):
    from starlette.responses import JSONResponse
    confirmation_identity(user)
    return JSONResponse({"confirmed":True},headers={"Cache-Control":"no-store","Vary":"Authorization, Cookie"})


def confirmation_async_policy_dependency(auth,authorize,*,limiter=None,namespace="confirm-password"):
    """Authorize first, then run existing synchronous verification off the event loop."""
    from inspect import isawaitable,iscoroutinefunction
    from starlette.concurrency import run_in_threadpool
    if not callable(authorize):raise TypeError("Expected policy")
    limiter=auth.limiter if limiter is None else limiter
    if not callable(getattr(limiter,"allow",None)):raise TypeError("Password confirmation limiter required")
    confirmation_rate_key(1,namespace)
    async def dependency(data:Confirmation,user=Depends(auth.current_user)):
        confirmation_identity(user)
        try:
            if iscoroutinefunction(authorize):decision=await authorize(user)
            else:
                decision=await run_in_threadpool(authorize,user)
                if isawaitable(decision):decision=await decision
        except Exception:raise HTTPException(503,"Confirmation unavailable",headers={"Cache-Control":"no-store"}) from None
        if decision is not True:raise HTTPException(403,"Forbidden",headers={"Cache-Control":"no-store"})
        return await run_in_threadpool(confirmation_execute,auth,user,data,limiter=limiter,namespace=namespace)
    return dependency
