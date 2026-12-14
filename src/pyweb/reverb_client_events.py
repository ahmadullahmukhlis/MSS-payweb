"""Application-defined client events with server-owned sender and explicit channel policy."""
import json,re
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
    router=APIRouter(prefix="/broadcast/client-events")
    def publish(user,channel,name,raw):
        event=events.get(name)
        if event is None or not NAME.fullmatch(channel):raise HTTPException(404,"Event unavailable")
        sender=subject_for(user)
        if not isinstance(sender,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,160}",sender):raise HTTPException(403,"Event denied")
        if limiter.allow("client-event:"+sender) is not True:raise HTTPException(429,"Too many events")
        try:
            obj=json.loads(raw)
            if not isinstance(obj,dict) or set(obj)-event.schema.model_fields.keys():raise ValueError("Unexpected fields")
            data=event.schema.model_validate(obj,strict=True)
        except (ValueError,TypeError,RecursionError,ValidationError):raise HTTPException(422,"Invalid event") from None
        if event.authorize(user,channel,data) is not True:raise HTTPException(403,"Event denied")
        payload={"event":"client-"+name,"sender":sender,"data":data.model_dump(mode="json")}
        if len(json.dumps(payload,allow_nan=False).encode())>32768:raise HTTPException(413,"Event too large")
        bus.publish(channel,payload)
    @router.post("/{channel}/{name}",status_code=204)
    async def emit(channel:str,name:str,request:Request,user=Depends(current_user)):
        from fastapi import Response
        if request.headers.get("content-type","").split(";")[0].strip().lower()!="application/json":raise HTTPException(415,"JSON required")
        raw=bytearray()
        async for chunk in request.stream():
            if len(raw)+len(chunk)>16384:raise HTTPException(413,"Event too large")
            raw.extend(chunk)
        await run_in_threadpool(publish,user,channel,name,bytes(raw))
        return Response(status_code=204,headers={"Cache-Control":"no-store"})
    return router
