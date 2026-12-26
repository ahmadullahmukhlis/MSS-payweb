"""Expose only explicitly public flash keys to the authenticated browser."""
from typing import Annotated
from fastapi import APIRouter,HTTPException,Request
from pydantic import BaseModel,ConfigDict,Field
from .strict_account_json_route import strict_account_json_route
from .session_flash import SessionFlash

Name=Annotated[str,Field(min_length=1,max_length=80,pattern=r"^[A-Za-z_][A-Za-z0-9_.-]*$")]

class FlashSelection(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    names:list[Name]=Field(min_length=1,max_length=32)

class FlashForget(FlashSelection):
    confirmed:bool

def public_flash_router(service,*,public_keys):
    if not isinstance(service,SessionFlash):raise TypeError("Expected session flash service")
    keys=service._selection(public_keys)
    if any(key in ('__proto__','constructor','prototype') for key in keys):raise ValueError('Unsafe public flash key')
    allowed=frozenset(keys)
    router=APIRouter(prefix="/account/flash",route_class=strict_account_json_route(max_bytes=8192,max_depth=4,max_nodes=100))

    def select(data):
        if len(set(data.names))!=len(data.names):raise HTTPException(422,"Duplicate flash selection")
        if not set(data.names)<=allowed:raise HTTPException(403,"Flash selection denied")
        return data.names

    def invoke(operation,request,names):
        try:return operation(request,names)
        except ValueError:raise HTTPException(422,"Invalid flash snapshot") from None

    @router.post("/peek")
    def peek(data:FlashSelection,request:Request):
        return {"data":invoke(service.peek_many,request,select(data))}

    @router.post("/consume")
    def consume(data:FlashSelection,request:Request):
        return {"data":invoke(service.pull_many,request,select(data))}

    @router.post("/presence")
    def presence(data:FlashSelection,request:Request):
        names=select(data)
        present=invoke(service.existing_names,request,names)
        return {"present":present,"missing":[name for name in names if name not in present]}

    @router.post("/forget")
    def forget(data:FlashForget,request:Request):
        if data.confirmed is not True:raise HTTPException(403,"Confirmation required")
        return {"removed":invoke(service.forget_many,request,select(data))}
    return router

def install_public_flash(app,auth,*,public_keys,prefix="/api",service=None):
    import re
    if getattr(auth,"spa_sessions",False) is not True:raise ValueError("SPA cookie authentication required")
    if not isinstance(prefix,str) or (prefix and not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",prefix)):raise ValueError("Invalid flash prefix")
    keys=SessionFlash(auth.sessions)._selection(public_keys)
    configuration=(auth,keys,prefix,service)
    previous=getattr(app.state,"mss_public_flash",None)
    if previous is not None:
        if previous!=configuration:raise ValueError("Public flash configuration changed")
        return False
    flash=SessionFlash(auth.sessions) if service is None else service
    if not isinstance(flash,SessionFlash) or flash.sessions is not auth.sessions:raise ValueError("Flash service must use the same browser sessions")
    app.include_router(public_flash_router(flash,public_keys=keys),prefix=prefix)
    app.state.mss_public_flash=configuration
    return True
