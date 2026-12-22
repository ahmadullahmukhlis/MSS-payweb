from fastapi import Depends,HTTPException
from pydantic import BaseModel,Field
from argon2.exceptions import VerificationError,InvalidHashError
from .auth import User
class Confirmation(BaseModel):
    password:str=Field(min_length=1,max_length=256)
def confirm_password(auth, *, limiter=None):
    # Use a separate account-key namespace; the default is shared by all
    # confirmation dependencies on this Auth instance.
    limiter = auth.limiter if limiter is None else limiter
    if not callable(getattr(limiter, 'allow', None)):
        raise TypeError('Password confirmation limiter required')
    def dependency(data:Confirmation,user=Depends(auth.current_user)):
        try:
            allowed = limiter.allow(f'confirm-password:{user["id"]}')
        except Exception:
            raise HTTPException(503, 'Password confirmation temporarily unavailable',
                                headers={'Cache-Control':'no-store'}) from None
        if allowed is not True:
            raise HTTPException(429, 'Too many confirmation attempts',
                                headers={'Cache-Control':'no-store'})
        with auth.db.transaction() as s:
            row=s.get(User,user["id"])
            try:valid=auth.hasher.verify(row.password_hash if row else auth.dummy,data.password)
            except (VerificationError,InvalidHashError):valid=False
            if row is None or not valid:raise HTTPException(403,"Password confirmation failed",headers={"Cache-Control":"no-store"})
        return user
    return dependency

def confirmation_identity(user):
    if not isinstance(user,dict) or type(user.get("id")) is not int or not 1<=user["id"]<2**63:raise HTTPException(401,"Invalid identity")
    return user["id"]

def confirmation_rate_key(uid,namespace='confirm-password'):
    import re
    if type(uid) is not int or uid<1 or not isinstance(namespace,str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}",namespace):raise ValueError("Invalid confirmation key")
    return f"{namespace}:{uid}"

def confirmation_rate_require(limiter,uid,namespace='confirm-password'):
    key=confirmation_rate_key(uid,namespace)
    try:allowed=limiter.allow(key)
    except Exception:raise HTTPException(503,"Confirmation unavailable",headers={"Cache-Control":"no-store"}) from None
    if allowed is not True:raise HTTPException(429,"Too many attempts",headers={"Cache-Control":"no-store"})
    return uid

def confirmation_password_value(data):
    if not isinstance(data,Confirmation):raise TypeError("Expected confirmation")
    if len(data.password.encode("utf-8"))>1024:raise HTTPException(422,"Invalid confirmation")
    return data.password

def confirmation_verify(auth,uid,password):
    with auth.db.transaction() as s:
        row=s.get(User,uid)
        try:valid=auth.hasher.verify(row.password_hash if row else auth.dummy,password)
        except (VerificationError,InvalidHashError):valid=False
        if row is None or valid is not True:raise HTTPException(403,"Password confirmation failed",headers={"Cache-Control":"no-store"})
    return uid

def confirmation_execute(auth,user,data,*,limiter=None,namespace='confirm-password'):
    uid=confirmation_identity(user);confirmation_rate_require(auth.limiter if limiter is None else limiter,uid,namespace)
    confirmation_verify(auth,uid,confirmation_password_value(data))
    return user

def confirmation_authorized(auth,user,data,authorize,**options):
    from .orm_tools import sync_call
    confirmation_identity(user)
    if not callable(authorize) or sync_call(authorize,user) is not True:raise HTTPException(403,"Forbidden")
    return confirmation_execute(auth,user,data,**options)

def confirmation_dependency(auth,*,limiter=None,namespace='confirm-password'):
    def dependency(data:Confirmation,user=Depends(auth.current_user)):
        return confirmation_execute(auth,user,data,limiter=limiter,namespace=namespace)
    return dependency

def confirmation_policy_dependency(auth,authorize,**options):
    if not callable(authorize):raise TypeError("Expected policy")
    def dependency(data:Confirmation,user=Depends(auth.current_user)):
        return confirmation_authorized(auth,user,data,authorize,**options)
    return dependency

def confirmation_private_response(user):
    from starlette.responses import JSONResponse
    confirmation_identity(user)
    return JSONResponse({"confirmed":True},headers={"Cache-Control":"no-store","Vary":"Authorization, Cookie"})
