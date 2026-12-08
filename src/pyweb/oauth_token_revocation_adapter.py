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
