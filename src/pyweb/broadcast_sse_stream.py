import asyncio
import json
from fastapi import APIRouter, Depends, HTTPException, Request
from starlette.responses import StreamingResponse

def sse_router(bus,current_user,authorize,*,interval=1,max_polls=300):
    if not .1<=interval<=30 or not 1<=max_polls<=3600: raise ValueError("Invalid stream settings")
    router=APIRouter()
    @router.get("/broadcast-stream/{channel}")
    async def stream(channel:str,request:Request,user=Depends(current_user)):
        if not authorize(user,channel): raise HTTPException(403)
        raw=request.headers.get("last-event-id","0")
        if not raw.isascii() or not raw.isdecimal() or len(raw)>18: raise HTTPException(400)
        cursor=int(raw)
        async def generate():
            nonlocal cursor
            for _ in range(max_polls):
                if await request.is_disconnected(): break
                if not await asyncio.to_thread(authorize,user,channel): break
                rows=await asyncio.to_thread(bus.poll,channel,cursor,100)
                for row in rows:
                    cursor=row["id"]
                    yield f"id: {cursor}\ndata: {json.dumps(row['payload'],allow_nan=False)}\n\n"
                if not rows: yield ": heartbeat\n\n"
                await asyncio.sleep(interval)
        return StreamingResponse(generate(),media_type="text/event-stream",headers={"Cache-Control":"no-store","X-Accel-Buffering":"no"})
    return router
