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

def validate_stream_settings(interval,max_polls,max_events,max_frame_bytes):
    import math
    if type(interval) not in (int,float) or not math.isfinite(interval) or not .1<=interval<=30 or type(max_polls) is not int or not 1<=max_polls<=3600 or type(max_events) is not int or not 1<=max_events<=100000 or type(max_frame_bytes) is not int or not 64<=max_frame_bytes<=1048576:raise ValueError("Invalid stream settings")
    return interval,max_polls,max_events,max_frame_bytes

def parse_cursor(raw):
    if not isinstance(raw,str) or not 1<=len(raw)<=18 or not raw.isascii() or not raw.isdecimal():raise ValueError("Invalid cursor")
    return int(raw)

def event_frame(identity,payload,*,max_frame_bytes=65536):
    validate_stream_settings(1,1,1,max_frame_bytes)
    if type(identity) is not int or not 1<=identity<10**18:raise ValueError("Invalid event ID")
    raw=f"id: {identity}\ndata: {json.dumps(payload,allow_nan=False,ensure_ascii=True,separators=(',',':'))}\n\n".encode()
    if len(raw)>max_frame_bytes:raise ValueError("Event exceeds budget")
    return raw

def heartbeat_frame():
    return b": heartbeat\n\n"

def prepare_frames(rows,cursor,*,limit=100,max_frame_bytes=65536):
    from itertools import islice
    if type(limit) is not int or not 1<=limit<=100 or type(cursor) is not int or cursor<0:raise ValueError("Invalid poll")
    frames=[]
    for row in islice(rows,limit+1):
        if len(frames)>=limit or type(row["id"]) is not int or row["id"]<=cursor:raise ValueError("Invalid event sequence")
        cursor=row["id"];frames.append((cursor,event_frame(cursor,row["payload"],max_frame_bytes=max_frame_bytes)))
    return tuple(frames)

def stream_headers():
    return {"Cache-Control":"no-store","X-Accel-Buffering":"no","X-Content-Type-Options":"nosniff"}

async def checked_stream(bus,request,user,channel,authorize,*,cursor=0,interval=1,max_polls=300,max_events=10000,max_frame_bytes=65536):
    validate_stream_settings(interval,max_polls,max_events,max_frame_bytes)
    if type(cursor) is not int or not 0<=cursor<10**18:raise ValueError("Invalid cursor")
    count=0
    for poll in range(max_polls):
        if await request.is_disconnected() or user is None or await asyncio.to_thread(authorize,user,channel) is not True:return
        limit=min(100,max_events-count)
        rows=await asyncio.to_thread(bus.poll,channel,cursor,limit)
        frames=prepare_frames(rows,cursor,limit=limit,max_frame_bytes=max_frame_bytes)
        for cursor,frame in frames:
            if await request.is_disconnected():return
            yield frame
            count+=1
        if count>=max_events:return
        if not frames:yield heartbeat_frame()
        if poll+1<max_polls:await asyncio.sleep(interval)

def stream_response(generator):
    return StreamingResponse(generator,media_type="text/event-stream",headers=stream_headers())

def request_cursor(request):
    values=request.headers.getlist("last-event-id")
    if len(values)>1:raise HTTPException(400,"Ambiguous cursor")
    try:return parse_cursor(values[0] if values else "0")
    except ValueError:raise HTTPException(400,"Invalid cursor") from None

def strict_sse_router(bus,current_user,authorize,**options):
    validate_stream_settings(options.get("interval",1),options.get("max_polls",300),options.get("max_events",10000),options.get("max_frame_bytes",65536))
    if set(options)-{"interval","max_polls","max_events","max_frame_bytes"}:raise ValueError("Unknown settings")
    router=APIRouter()
    @router.get("/broadcast-stream/{channel}")
    async def stream(channel:str,request:Request,user=Depends(current_user)):
        if user is None or await asyncio.to_thread(authorize,user,channel) is not True:raise HTTPException(403)
        return stream_response(checked_stream(bus,request,user,channel,authorize,cursor=request_cursor(request),**options))
    return router
