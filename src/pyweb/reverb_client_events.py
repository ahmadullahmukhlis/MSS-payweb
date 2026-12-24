"""Application-defined client events with server-owned sender and explicit channel policy."""
import re
from .orm_tools import sync_call
from .storage_atomic_json_document import document_bytes,document_decode
from dataclasses import dataclass
from fastapi import APIRouter,Depends,HTTPException,Request
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel,ValidationError
from .redis_broadcast import NAME
@dataclass(frozen=True)
class Event:
    schema:type
    authorize:object
    def __post_init__(self):
        if not isinstance(self.schema,type) or not issubclass(self.schema,BaseModel) or not callable(self.authorize):raise TypeError("Typed schema and policy required")
def client_event_router(bus,current_user,events,limiter,subject_for):
    events=dict(events)
    if not 1<=len(events)<=50 or any(not isinstance(k,str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}",k) or not isinstance(v,Event) for k,v in events.items()):raise ValueError("Invalid event catalog")
    if not callable(subject_for) or not callable(getattr(limiter,"allow",None)):raise TypeError("Subject resolver and limiter required")
    if not callable(current_user) or not callable(getattr(bus,"publish",None)):
        raise TypeError("Authentication and publisher required")
    safe={"Cache-Control":"no-store"}
    router=APIRouter(prefix="/broadcast/client-events")
    def publish(user,channel,name,raw):
        event=events.get(name)
        if event is None or not NAME.fullmatch(channel):raise HTTPException(404,"Event unavailable",headers=safe)
        if user is None:raise HTTPException(403,"Event denied",headers=safe)
        sender=sync_call(subject_for,user)
        if not isinstance(sender,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,160}",sender):raise HTTPException(403,"Event denied",headers=safe)
        if sync_call(limiter.allow,"client-event:"+sender) is not True:raise HTTPException(429,"Too many events",headers=safe)
        try:
            obj=document_decode(raw,maximum=16384)
            if not isinstance(obj,dict) or set(obj)-event.schema.model_fields.keys():raise ValueError("Unexpected fields")
            data=event.schema.model_validate(obj,strict=True)
        except (ValueError,TypeError,RecursionError,ValidationError):raise HTTPException(422,"Invalid event",headers=safe) from None
        try:
            payload=document_decode(document_bytes({"event":"client-"+name,"sender":sender,
                "data":data.model_dump(mode="json")},maximum=32768),maximum=32768)
        except (ValueError,TypeError,UnicodeError,RecursionError):
            raise HTTPException(422,"Invalid or oversized event",headers=safe) from None
        if sync_call(event.authorize,user,channel,data) is not True:raise HTTPException(403,"Event denied",headers=safe)
        sync_call(bus.publish,channel,payload)
    @router.post("/{channel}/{name}",status_code=204)
    async def emit(channel:str,name:str,request:Request,user=Depends(current_user)):
        from fastapi import Response
        types=request.headers.getlist("content-type")
        if len(types)!=1 or types[0].split(";")[0].strip().lower()!="application/json":raise HTTPException(415,"JSON required",headers=safe)
        raw=bytearray()
        async for chunk in request.stream():
            if len(raw)+len(chunk)>16384:raise HTTPException(413,"Event too large",headers=safe)
            raw.extend(chunk)
        await run_in_threadpool(publish,user,channel,name,bytes(raw))
        return Response(status_code=204,headers={"Cache-Control":"no-store"})
    return router
