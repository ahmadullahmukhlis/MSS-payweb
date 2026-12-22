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

def validate_bounded_stream_settings(interval,max_polls,max_events,max_frame_bytes):
    import math
    if type(interval) not in (int,float) or not math.isfinite(interval) or not .1<=interval<=30 or type(max_polls) is not int or not 1<=max_polls<=3600 or type(max_events) is not int or not 1<=max_events<=100000 or type(max_frame_bytes) is not int or not 64<=max_frame_bytes<=1048576:raise ValueError("Invalid stream settings")
    return interval,max_polls,max_events,max_frame_bytes


def event_frame(identity,payload,*,max_frame_bytes=65536):
    validate_bounded_stream_settings(1,1,1,max_frame_bytes)
    if type(identity) is not int or not 1<=identity<10**18:raise ValueError("Invalid event ID")
    raw=f"id: {identity}\ndata: {json.dumps(payload,allow_nan=False,ensure_ascii=True,separators=(',',':'))}\n\n".encode()
    if len(raw)>max_frame_bytes:raise ValueError("Event exceeds budget")
    return raw

def heartbeat_bytes():
    return b": heartbeat\n\n"

def prepare_frames(rows,cursor,*,limit=100,max_frame_bytes=65536):
    from itertools import islice
    if type(limit) is not int or not 1<=limit<=100 or type(cursor) is not int or cursor<0:raise ValueError("Invalid poll")
    frames=[]
    for row in islice(rows,limit+1):
        if len(frames)>=limit or type(row["id"]) is not int or row["id"]<=cursor:raise ValueError("Invalid event sequence")
        cursor=row["id"];frames.append((cursor,event_frame(cursor,row["payload"],max_frame_bytes=max_frame_bytes)))
    return tuple(frames)

def bounded_stream_headers():
    return {"Cache-Control":"no-store","X-Accel-Buffering":"no","X-Content-Type-Options":"nosniff"}

async def bounded_stream_frames(bus,request,user,channel,authorize,*,cursor=0,interval=1,max_polls=300,max_events=10000,max_frame_bytes=65536):
    validate_bounded_stream_settings(interval,max_polls,max_events,max_frame_bytes)
    if type(cursor) is not int or not 0<=cursor<10**18:raise ValueError("Invalid cursor")
    count=0
    for poll in range(max_polls):
        if await request.is_disconnected() or user is None or await asyncio.to_thread(authorize,user,channel) is not True:return
        limit=min(100,max_events-count)
        rows=await asyncio.to_thread(bus.poll,channel,cursor,limit)
        frames=prepare_frames(rows,cursor,limit=limit,max_frame_bytes=max_frame_bytes)
        for cursor,frame in frames:
            if await request.is_disconnected() or await asyncio.to_thread(authorize,user,channel) is not True:return
            yield frame
            count+=1
        if count>=max_events:return
        if not frames:
            if await request.is_disconnected() or await asyncio.to_thread(authorize,user,channel) is not True:return
            yield heartbeat_bytes()
        if poll+1<max_polls:await asyncio.sleep(interval)

def stream_response(generator):
    return StreamingResponse(generator,media_type="text/event-stream",headers=bounded_stream_headers())

def request_cursor(request):
    values=request.headers.getlist("last-event-id")
    if len(values)>1:raise HTTPException(400,"Ambiguous cursor")
    try:return parse_cursor(values[0] if values else "0")
    except ValueError:raise HTTPException(400,"Invalid cursor") from None

def bounded_sse_router(bus,current_user,authorize,**options):
    validate_bounded_stream_settings(options.get("interval",1),options.get("max_polls",300),options.get("max_events",10000),options.get("max_frame_bytes",65536))
    if set(options)-{"interval","max_polls","max_events","max_frame_bytes"}:raise ValueError("Unknown settings")
    router=APIRouter()
    @router.get("/broadcast-stream/{channel}")
    async def stream(channel:str,request:Request,user=Depends(current_user)):
        if user is None or await asyncio.to_thread(authorize,user,channel) is not True:raise HTTPException(403)
        return stream_response(bounded_stream_frames(bus,request,user,channel,authorize,cursor=request_cursor(request),**options))
    return router

def sse_retry_frame(milliseconds):
    if type(milliseconds) is not int or not 100<=milliseconds<=60000:raise ValueError("Invalid retry delay")
    return f"retry: {milliseconds}\n\n".encode("ascii")

def sse_named_frame(identity,event,payload,*,max_frame_bytes=65536):
    import re
    if not isinstance(event,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,127}",event):raise ValueError("Invalid event name")
    raw=b"event: "+event.encode("ascii")+b"\n"+event_frame(identity,payload,max_frame_bytes=max_frame_bytes)
    if len(raw)>max_frame_bytes:raise ValueError("Frame exceeds budget")
    return raw

def sse_frame_inventory(rows,after,*,limit=100,max_frame_bytes=65536):
    rows=validate_poll_rows(rows,after,limit=limit)
    return tuple((r["id"],sse_named_frame(r["id"],r["event"],r["payload"],max_frame_bytes=max_frame_bytes)) for r in rows)

def sse_byte_budget(maximum):
    if type(maximum) is not int or not 1<=maximum<=1073741824:raise ValueError("Invalid stream budget")
    return maximum

async def sse_bounded_bytes(frames,*,maximum):
    maximum=sse_byte_budget(maximum);total=0
    async for frame in frames:
        if not isinstance(frame,bytes):raise TypeError("Expected bytes")
        total+=len(frame)
        if total>maximum:return
        yield frame

async def sse_observed_frames(frames,observe):
    from inspect import isawaitable
    if not callable(observe):raise TypeError("Expected observer")
    count=total=0
    try:
        async for frame in frames:
            count+=1;total+=len(frame);yield frame
    finally:
        result=observe({"frames":count,"bytes":total})
        if isawaitable(result):await result

def sse_budget_response(frames,*,maximum,observe=None):
    source=sse_bounded_bytes(frames,maximum=maximum)
    if observe is not None:source=sse_observed_frames(source,observe)
    return stream_response(source)

def sse_cursor_headers(cursor):
    if type(cursor) is not int or not 0<=cursor<10**18:raise ValueError("Invalid cursor")
    return {"Last-Event-ID":str(cursor)}

def sse_stream_report(frames):
    if not isinstance(frames,(tuple,list)) or len(frames)>1000 or any(not isinstance(v,bytes) for v in frames):raise ValueError("Invalid inventory")
    return {"frames":len(frames),"bytes":sum(map(len,frames))}

def sse_budget_router(bus,current_user,authorize,*,maximum=1048576,**options):
    sse_byte_budget(maximum)
    validate_bounded_stream_settings(options.get("interval",1),options.get("max_polls",300),options.get("max_events",10000),options.get("max_frame_bytes",65536))
    if set(options)-{"interval","max_polls","max_events","max_frame_bytes"}:raise ValueError("Unknown settings")
    router=APIRouter()
    @router.get("/broadcast-stream/{channel}")
    async def stream(channel:str,request:Request,user=Depends(current_user)):
        if user is None or await asyncio.to_thread(authorize,user,channel) is not True:raise HTTPException(403)
        return sse_budget_response(bounded_stream_frames(bus,request,user,channel,authorize,cursor=request_cursor(request),**options),maximum=maximum)
    return router

def stream_byte_policy(*,max_events=1000,max_bytes=1048576,max_frame_bytes=65536):
    validate_bounded_stream_settings(1,1,max_events,max_frame_bytes)
    if type(max_bytes) is not int or not 64<=max_bytes<=1073741824:raise ValueError('Invalid byte budget')
    return {'max_events':max_events,'max_bytes':max_bytes,'max_frame_bytes':max_frame_bytes}

def stream_page_budget(rows,cursor,policy,*,used_bytes=0,used_events=0):
    p=stream_byte_policy(**policy)
    if type(used_bytes) is not int or not 0<=used_bytes<=p['max_bytes'] or type(used_events) is not int or not 0<=used_events<=p['max_events']:raise ValueError('Invalid usage')
    frames=prepare_frames(rows,cursor,max_frame_bytes=p['max_frame_bytes']);out=[]
    for ident,frame in frames:
        if used_events>=p['max_events'] or used_bytes+len(frame)>p['max_bytes']:break
        out.append((ident,frame));used_events+=1;used_bytes+=len(frame);cursor=ident
    return {'frames':tuple(out),'cursor':cursor,'used_bytes':used_bytes,'used_events':used_events,'truncated':len(out)!=len(frames)}

def stream_budget_remaining(policy,*,used_bytes,used_events):
    p=stream_byte_policy(**policy)
    if type(used_bytes) is not int or not 0<=used_bytes<=p['max_bytes'] or type(used_events) is not int or not 0<=used_events<=p['max_events']:raise ValueError('Invalid usage')
    return {'bytes':p['max_bytes']-used_bytes,'events':p['max_events']-used_events}

def stream_budget_exhausted(policy,**usage):
    return not all(stream_budget_remaining(policy,**usage).values())

def stream_cursor_header(cursor):
    if type(cursor) is not int or not 0<=cursor<10**18:raise ValueError('Invalid cursor')
    return {'Last-Event-ID':str(cursor)}

def stream_checkpoint(cursor,policy,*,used_bytes=0,used_events=0):
    stream_cursor_header(cursor);p=stream_byte_policy(**policy);stream_budget_remaining(p,used_bytes=used_bytes,used_events=used_events)
    return {'cursor':cursor,'policy':p,'used_bytes':used_bytes,'used_events':used_events}

def stream_checkpoint_restore(document):
    if not isinstance(document,dict) or set(document)!={'cursor','policy','used_bytes','used_events'}:raise ValueError('Invalid checkpoint')
    return stream_checkpoint(**document)

def stream_checkpoint_page(document,rows):
    state=stream_checkpoint_restore(document);page=stream_page_budget(rows,state['cursor'],state['policy'],used_bytes=state['used_bytes'],used_events=state['used_events'])
    return page,stream_checkpoint(page['cursor'],state['policy'],used_bytes=page['used_bytes'],used_events=page['used_events'])

async def stream_budgeted_frames(bus,request,user,channel,authorize,*,checkpoint,interval=1,max_polls=300):
    state=stream_checkpoint_restore(checkpoint);validate_stream_settings(interval,max_polls,100)
    for i in range(max_polls):
        if stream_budget_exhausted(state['policy'],used_bytes=state['used_bytes'],used_events=state['used_events']) or user is None or await request.is_disconnected() or await asyncio.to_thread(authorize,user,channel) is not True:return
        rows=await asyncio.to_thread(bus.poll,channel,state['cursor'],100)
        page,next_state=stream_checkpoint_page(state,rows)
        for _,frame in page['frames']:
            if await request.is_disconnected() or await asyncio.to_thread(authorize,user,channel) is not True:return
            yield frame
        state=next_state
        if page['truncated']:return
        if not rows:
            raw=heartbeat_bytes()
            if state['used_bytes']+len(raw)>state['policy']['max_bytes']:return
            if await request.is_disconnected() or await asyncio.to_thread(authorize,user,channel) is not True:return
            yield raw
            state['used_bytes']+=len(raw)
        if i+1<max_polls:await asyncio.sleep(interval)

def stream_budgeted_response(bus,request,user,channel,authorize,**options):
    return stream_response(stream_budgeted_frames(bus,request,user,channel,authorize,**options))
