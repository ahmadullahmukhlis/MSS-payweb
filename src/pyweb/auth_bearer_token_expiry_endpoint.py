"""Bearer-token lifetime admission and private response helpers."""
import math
import re
import time
from fastapi import APIRouter,Depends,HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from .auth import Token

PRIVATE={"Cache-Control":"no-store","Pragma":"no-cache","Vary":"Authorization, Cookie"}


def invalid_token():
    return HTTPException(401,"Invalid token",headers={**PRIVATE,"WWW-Authenticate":"Bearer"})


def unavailable():
    return HTTPException(503,"Token lifetime unavailable",headers=PRIVATE)


def lifetime_router(auth):
    return strict_lifetime_router(auth,clock=time.time)


def token_expiry_timestamp(value):
    if type(value) is not int or not 0<=value<2**63:raise ValueError("Invalid token timestamp")
    return value


def token_lifetime(expires_at,now):
    expiry,now=map(token_expiry_timestamp,(expires_at,now))
    return {"expires_at":expiry,"expires_in":max(0,expiry-now)}


def token_expired(expires_at,now):
    return token_lifetime(expires_at,now)["expires_in"]==0


def token_require_live(expires_at,now):
    row=token_lifetime(expires_at,now)
    if not row["expires_in"]:raise invalid_token()
    return row


def validate_minimum(minimum):
    if type(minimum) is not int or not 1<=minimum<2**63:raise ValueError("Invalid minimum")
    return minimum


def token_require_remaining(expires_at,now,*,minimum=1):
    minimum=validate_minimum(minimum)
    row=token_require_live(expires_at,now)
    if row["expires_in"]<minimum:
        raise HTTPException(401,"Token lifetime insufficient",headers={**PRIVATE,"WWW-Authenticate":"Bearer"})
    return row


def valid_owner(value):
    return type(value) is int and 1<=value<2**63


def token_owner_lifetime(row,user_id,now):
    if not valid_owner(user_id) or row is None or not valid_owner(row.user_id) or row.user_id!=user_id:
        raise invalid_token()
    return token_require_live(row.expires,now)


def token_lookup_lifetime(session,auth,credentials,user,*,now):
    if not isinstance(user,dict) or not valid_owner(user.get("id")) or not isinstance(credentials,HTTPAuthorizationCredentials) or credentials.scheme.lower()!="bearer" or not re.fullmatch(r"[A-Za-z0-9._~+/-]{1,512}={0,2}",credentials.credentials):
        raise invalid_token()
    return token_owner_lifetime(session.get(Token,auth.digest(credentials.credentials)),user["id"],now)


def token_lifetime_response(report):
    from starlette.responses import JSONResponse
    if not isinstance(report,dict) or set(report)!={"expires_at","expires_in"} or type(report["expires_in"]) is not int or not 1<=report["expires_in"]<=token_expiry_timestamp(report["expires_at"]):raise ValueError("Invalid lifetime")
    return JSONResponse(report,headers=PRIVATE)


def clock_timestamp(clock):
    value=clock()
    if type(value) not in (int,float) or value<0 or value>=2**63 or (type(value) is float and not math.isfinite(value)):
        raise ValueError("Invalid clock")
    return token_expiry_timestamp(int(value))


def token_lifetime_dependency(auth,*,minimum=1,clock=time.time):
    minimum=validate_minimum(minimum)
    if not callable(clock):raise ValueError("Invalid lifetime policy")
    def verify(credentials:HTTPAuthorizationCredentials=Depends(auth.bearer),user=Depends(auth.current_user)):
        try:
            now=clock_timestamp(clock)
            with auth.db.transaction() as s:row=token_lookup_lifetime(s,auth,credentials,user,now=now)
            return token_require_remaining(row["expires_at"],now,minimum=minimum)
        except HTTPException:
            raise
        except Exception:
            raise unavailable() from None
    return verify


def strict_lifetime_router(auth,*,clock=time.time,minimum=1):
    router=APIRouter(prefix="/auth",tags=["auth"])
    dependency=token_lifetime_dependency(auth,clock=clock,minimum=minimum)
    @router.get("/token/lifetime")
    def lifetime(report=Depends(dependency)):
        return token_lifetime_response(report)
    return router
