from fastapi import APIRouter,Depends,Request,HTTPException
from starlette.responses import Response
from urllib.parse import parse_qs

def revocation_router(authenticate,revoke):
    router=APIRouter()
    @router.post("/oauth/revoke")
    async def endpoint(request:Request,client=Depends(authenticate)):
        if client is None:raise HTTPException(401)
        if request.headers.get("content-type","").split(";")[0].strip().lower()!="application/x-www-form-urlencoded":raise HTTPException(415)
        chunks=bytearray()
        async for part in request.stream():
            chunks.extend(part)
            if len(chunks)>8192:raise HTTPException(413)
        try:fields=parse_qs(chunks.decode(),max_num_fields=10,strict_parsing=True)
        except (ValueError,UnicodeError):raise HTTPException(400) from None
        tokens=fields.get("token",[])
        if len(tokens)!=1 or not tokens[0]:raise HTTPException(400)
        from starlette.concurrency import run_in_threadpool
        await run_in_threadpool(revoke,client,tokens[0])
        return Response(status_code=200,headers={"Cache-Control":"no-store"})
    return router

def revocation_limit(value):
    if type(value) is not int or not 1<=value<=8192:raise ValueError("Invalid request limit")
    return value

def revocation_content_type(value):
    if not isinstance(value,str) or value.split(";")[0].strip().lower()!="application/x-www-form-urlencoded":raise HTTPException(415)

def revocation_parse(raw,*,maximum=8192):
    import re
    if not isinstance(raw,bytes) or len(raw)>revocation_limit(maximum):raise HTTPException(413)
    try:
        text=raw.decode("ascii")
        if re.search(r"%(?![0-9a-fA-F]{2})",text):raise ValueError("Invalid escape")
        fields=parse_qs(text,max_num_fields=10,strict_parsing=True,keep_blank_values=True,errors="strict")
    except (ValueError,UnicodeError):raise HTTPException(400) from None
    if any(len(v)!=1 for v in fields.values()):raise HTTPException(400)
    token=fields.get("token",[""])[0]
    if not token or len(token)>4096 or any(not c.isprintable() or c.isspace() for c in token):raise HTTPException(400)
    hint=fields.get("token_type_hint",[None])[0]
    if hint is not None and (not hint or len(hint)>100 or not hint.isascii() or not hint.isprintable()):raise HTTPException(400)
    return {"token":token,"token_type_hint":hint}

async def revocation_read(request,*,maximum=8192):
    maximum=revocation_limit(maximum);revocation_content_type(request.headers.get("content-type"))
    raw=bytearray()
    async for chunk in request.stream():
        if len(raw)+len(chunk)>maximum:raise HTTPException(413)
        raw.extend(chunk)
    return revocation_parse(bytes(raw),maximum=maximum)

def revocation_require_client(client):
    if client is None:raise HTTPException(401,headers={"WWW-Authenticate":"Basic","Cache-Control":"no-store"})
    return client

def revocation_response():
    return Response(status_code=200,headers={"Cache-Control":"no-store","Pragma":"no-cache"})

def revocation_callbacks(authenticate,revoke):
    if not callable(authenticate) or not callable(revoke):raise TypeError("Expected callbacks")
    return authenticate,revoke

async def revocation_execute(revoke,client,form):
    from starlette.concurrency import run_in_threadpool
    from .orm_tools import sync_call
    revocation_require_client(client)
    await run_in_threadpool(sync_call,revoke,client,form["token"],form["token_type_hint"])
    return revocation_response()

def strict_revocation_router(authenticate,revoke,*,maximum=8192):
    revocation_callbacks(authenticate,revoke);revocation_limit(maximum)
    router=APIRouter()
    @router.post("/oauth/revoke")
    async def endpoint(request:Request,client=Depends(authenticate)):
        revocation_require_client(client)
        return await revocation_execute(revoke,client,await revocation_read(request,maximum=maximum))
    return router

def install_strict_revocation(app,authenticate,revoke,*,maximum=8192):
    from .core_router_versioned_group import _http_route_inventory
    if any(row["path"]=="/oauth/revoke" and "POST" in row["methods"] for row in _http_route_inventory(app)):raise ValueError("Route already installed")
    router=strict_revocation_router(authenticate,revoke,maximum=maximum)
    app.include_router(router)
    return router
