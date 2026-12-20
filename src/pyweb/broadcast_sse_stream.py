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

def parse_cursor(raw):
    if not isinstance(raw,str) or not 1<=len(raw)<=18 or not raw.isascii() or not raw.isdecimal():raise ValueError("Invalid event cursor")
    return int(raw)

def validate_stream_settings(interval,max_polls,limit):
    import math
    if type(interval) not in (float,int) or not math.isfinite(interval) or not .1<=interval<=30 or type(max_polls) is not int or not 1<=max_polls<=3600 or type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid stream settings")
    return interval,max_polls,limit

def encode_event(row,*,max_bytes=65536):
    if type(max_bytes) is not int or max_bytes<1 or not isinstance(row,dict) or type(row.get("id")) is not int or not 1<=row["id"]<10**18 or "payload" not in row:raise ValueError("Invalid event")
    data=f"id: {row['id']}\ndata: {json.dumps(row['payload'],allow_nan=False,ensure_ascii=True,separators=(',',':'))}\n\n"
    if len(data.encode("ascii"))>max_bytes:raise ValueError("Event exceeds budget")
    return data

def heartbeat_frame():
    return ": heartbeat\n\n"

def validate_poll_rows(rows,after,*,limit=100):
    if type(after) is not int or not 0<=after<10**18 or type(limit) is not int or not 1<=limit<=100 or not isinstance(rows,(tuple,list)) or len(rows)>limit:raise ValueError("Invalid poll page")
    for row in rows:
        if not isinstance(row,dict) or type(row.get("id")) is not int or not after<row["id"]<10**18 or "payload" not in row:raise ValueError("Invalid event order")
        after=row["id"]
    return tuple(rows)

def poll_frames(rows,after,*,limit=100,max_bytes=65536):
    rows=validate_poll_rows(rows,after,limit=limit)
    return {"frames":tuple(encode_event(row,max_bytes=max_bytes) for row in rows) if rows else (heartbeat_frame(),),"cursor":rows[-1]["id"] if rows else after}

def stream_headers():
    return {"Cache-Control":"no-store","X-Accel-Buffering":"no"}

async def authorized_frames(bus,user,channel,authorize,*,after=0,interval=1,max_polls=300,limit=100,max_bytes=65536,disconnected=None):
    validate_stream_settings(interval,max_polls,limit);validate_poll_rows([],after,limit=limit)
    if not isinstance(channel,str) or not 1<=len(channel)<=160 or not callable(authorize):raise ValueError("Invalid stream")
    for index in range(max_polls):
        if disconnected is not None and await disconnected():return
        if user is None or await asyncio.to_thread(authorize,user,channel) is not True:return
        rows=await asyncio.to_thread(bus.poll,channel,after,limit)
        page=poll_frames(rows,after,limit=limit,max_bytes=max_bytes)
        after=page["cursor"]
        for frame in page["frames"]:
            if disconnected is not None and await disconnected():return
            if await asyncio.to_thread(authorize,user,channel) is not True:return
            yield frame
        if index+1<max_polls:await asyncio.sleep(interval)

def checked_stream(bus,user,channel,authorize,**options):
    return StreamingResponse(authorized_frames(bus,user,channel,authorize,**options),media_type="text/event-stream",headers=stream_headers())

def strict_sse_router(bus,current_user,authorize,*,interval=1,max_polls=300,limit=100):
    validate_stream_settings(interval,max_polls,limit)
    router=APIRouter()
    @router.get("/broadcast-stream/{channel}")
    async def stream(channel:str,request:Request,user=Depends(current_user)):
        if not 1<=len(channel)<=160:raise HTTPException(400,"Invalid channel")
        if user is None or await asyncio.to_thread(authorize,user,channel) is not True:raise HTTPException(403)
        values=request.headers.getlist("last-event-id")
        try:
            if len(values)>1:raise ValueError("Duplicate cursor")
            after=parse_cursor(values[0] if values else "0")
        except ValueError:raise HTTPException(400,"Invalid event cursor") from None
        return checked_stream(bus,user,channel,authorize,after=after,interval=interval,max_polls=max_polls,limit=limit,disconnected=request.is_disconnected)
    return router

