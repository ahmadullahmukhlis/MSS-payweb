"""Owner-scoped management routes for existing delegated bearer tokens."""
from fastapi import APIRouter, Depends, HTTPException, Request, Response, Query, Path
from pydantic import BaseModel, ConfigDict, Field
from .sanctum import ScopedTokens
from .orm_tools import sync_call
import re

class Issue(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    abilities:list[str]=Field(min_length=1,max_length=100)
    ttl:int=Field(default=3600,ge=1,le=86400)

class TokenSelection(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    identities:list[str]=Field(min_length=1,max_length=100)


class RevokeSelection(TokenSelection):
    confirmed:bool


def token_router(auth,service,authorize):
    if not isinstance(service,ScopedTokens) or not callable(authorize):raise TypeError("Explicit token service and policy required")
    router=APIRouter(prefix="/account/tokens")
    def check(user,action,abilities=()):
        if user is None or sync_call(authorize,user,action,abilities) is not True:raise HTTPException(403,"Token management denied",headers={"Cache-Control":"no-store"})
    @router.post("",status_code=201)
    def issue(data:Issue,request:Request,response:Response,user=Depends(auth.current_user)):
        check(user,"issue",tuple(data.abilities))
        headers=request.headers.getlist("authorization")
        match=re.fullmatch(r"(?i:Bearer) ([A-Za-z0-9_-]{43})",headers[0]) if len(headers)==1 else None
        if match is None:raise HTTPException(401,"Parent credential required",headers={"Cache-Control":"no-store","WWW-Authenticate":"Bearer"})
        raw=match[1]
        try:result=service.issue(user["id"],raw,data.abilities,ttl=data.ttl)
        except PermissionError:raise HTTPException(403,"Token issuance denied",headers={"Cache-Control":"no-store"}) from None
        except ValueError:raise HTTPException(422,"Invalid token options",headers={"Cache-Control":"no-store"}) from None
        response.headers["Cache-Control"]="no-store"
        return result
    @router.get("")
    def listing(response:Response,after:str=Query("",max_length=32),limit:int=Query(20,ge=1,le=100),user=Depends(auth.current_user)):
        check(user,"list")
        try:result=service.listing(user["id"],after=after,limit=limit)
        except ValueError:raise HTTPException(422,"Invalid cursor",headers={"Cache-Control":"no-store"}) from None
        response.headers["Cache-Control"]="no-store"
        return result
    @router.post("/{identity}/rotate",status_code=201)
    def rotate(data:Issue,request:Request,response:Response,
               identity:str=Path(pattern=r"^[a-f0-9]{32}$"),user=Depends(auth.current_user)):
        check(user,"rotate",tuple(data.abilities))
        headers=request.headers.getlist("authorization")
        match=re.fullmatch(r"(?i:Bearer) ([A-Za-z0-9_-]{43})",headers[0]) if len(headers)==1 else None
        safe={"Cache-Control":"no-store"}
        if match is None:raise HTTPException(401,"Parent credential required",headers={**safe,"WWW-Authenticate":"Bearer"})
        try:result=service.rotate(user["id"],match[1],identity,data.abilities,ttl=data.ttl)
        except PermissionError:raise HTTPException(403,"Token rotation denied",headers=safe) from None
        except ValueError:raise HTTPException(422,"Invalid token options",headers=safe) from None
        response.headers.update(safe)
        return result

    @router.post("/batch/status")
    def batch_status(data:TokenSelection,response:Response,user=Depends(auth.current_user)):
        safe={"Cache-Control":"private, no-store"}
        check(user,"batch-status")
        try:result=service.token_status(user["id"],data.identities)
        except ValueError:raise HTTPException(422,"Invalid token selection",headers=safe) from None
        response.headers.update(safe)
        return {"data":[result[i] for i in data.identities if i in result],
                "unavailable":sum(i not in result for i in data.identities)}

    @router.post("/batch/revoke",status_code=204)
    def batch_revoke(data:RevokeSelection,user=Depends(auth.current_user)):
        safe={"Cache-Control":"private, no-store"}
        check(user,"batch-revoke")
        if data.confirmed is not True:
            raise HTTPException(403,"Revocation confirmation required",headers=safe)
        try:changed=service.revoke_many(user["id"],data.identities,confirmed=True)
        except ValueError:raise HTTPException(422,"Invalid token selection",headers=safe) from None
        if not changed:raise HTTPException(404,"Token selection unavailable",headers=safe)
        return Response(status_code=204,headers=safe)

    @router.delete("/{identity}",status_code=204)
    def revoke(identity:str=Path(pattern=r"^[a-f0-9]{32}$"),user=Depends(auth.current_user)):
        check(user,"revoke")
        if not service.revoke(user["id"],identity):raise HTTPException(404,"Token unavailable",headers={"Cache-Control":"no-store"})
        return Response(status_code=204,headers={"Cache-Control":"no-store"})
    return router
