import time
from fastapi import APIRouter,Depends,HTTPException,Response
from fastapi.security import HTTPAuthorizationCredentials
from .auth import Token
def lifetime_router(auth):
    router=APIRouter(prefix="/auth",tags=["auth"])
    @router.get("/token/lifetime")
    def lifetime(response:Response,credentials:HTTPAuthorizationCredentials=Depends(auth.bearer),user=Depends(auth.current_user)):
        now=int(time.time())
        with auth.db.transaction() as s:
            row=s.get(Token,auth.digest(credentials.credentials))
            if row is None or row.user_id!=user["id"] or row.expires<=now:raise HTTPException(401,"Invalid token")
            expiry=row.expires
        response.headers["Cache-Control"]="no-store"
        return {"expires_at":expiry,"expires_in":expiry-now}
    return router

def token_expiry_timestamp(value):
    if type(value) is not int or not 0<=value<2**63: raise ValueError("Invalid token timestamp")
    return value

def token_lifetime(expires_at,now):
    expiry,now=map(token_expiry_timestamp,(expires_at,now))
    return {"expires_at":expiry,"expires_in":max(0,expiry-now)}

def token_expired(expires_at,now):
    return token_lifetime(expires_at,now)["expires_in"]==0

def token_require_live(expires_at,now):
    row=token_lifetime(expires_at,now)
    if not row["expires_in"]: raise HTTPException(401,"Invalid token",headers={"Cache-Control":"no-store","WWW-Authenticate":"Bearer"})
    return row

def token_require_remaining(expires_at,now,*,minimum=1):
    if type(minimum) is not int or minimum<1: raise ValueError("Invalid minimum")
    row=token_require_live(expires_at,now)
    if row["expires_in"]<minimum: raise HTTPException(401,"Token lifetime insufficient",headers={"Cache-Control":"no-store","WWW-Authenticate":"Bearer"})
    return row

def token_owner_lifetime(row,user_id,now):
    if row is None or user_id is None or type(row.user_id) is not type(user_id) or row.user_id!=user_id: raise HTTPException(401,"Invalid token",headers={"Cache-Control":"no-store","WWW-Authenticate":"Bearer"})
    return token_require_live(row.expires,now)

def token_lookup_lifetime(session,auth,credentials,user,*,now):
    if not isinstance(user,dict) or "id" not in user or not isinstance(credentials,HTTPAuthorizationCredentials) or credentials.scheme.lower()!="bearer" or not credentials.credentials: raise HTTPException(401,"Invalid token",headers={"Cache-Control":"no-store","WWW-Authenticate":"Bearer"})
    return token_owner_lifetime(session.get(Token,auth.digest(credentials.credentials)),user["id"],now)

def token_lifetime_response(report):
    from starlette.responses import JSONResponse
    if not isinstance(report,dict) or set(report)!={"expires_at","expires_in"} or type(report["expires_in"]) is not int or not 1<=report["expires_in"]<=token_expiry_timestamp(report["expires_at"]): raise ValueError("Invalid lifetime")
    return JSONResponse(report,headers={"Cache-Control":"no-store","Pragma":"no-cache"})

def token_lifetime_dependency(auth,*,minimum=1,clock=time.time):
    if type(minimum) is not int or minimum<1 or not callable(clock): raise ValueError("Invalid lifetime policy")
    def verify(credentials:HTTPAuthorizationCredentials=Depends(auth.bearer),user=Depends(auth.current_user)):
        now=int(clock())
        with auth.db.transaction() as s: row=token_lookup_lifetime(s,auth,credentials,user,now=now)
        return token_require_remaining(row["expires_at"],now,minimum=minimum)
    return verify

def strict_lifetime_router(auth,*,clock=time.time):
    router=APIRouter(prefix="/auth",tags=["auth"])
    dependency=token_lifetime_dependency(auth,clock=clock)
    @router.get("/token/lifetime")
    def lifetime(report=Depends(dependency)):
        return token_lifetime_response(report)
    return router
