import json
import re
from dataclasses import dataclass
from .orm_tools import sync_call

def stream_name(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}",value):raise ValueError("Invalid stream name")
    return value

def event_bytes(event,maximum=65536):
    if not isinstance(event,dict) or type(maximum) is not int or not 1<=maximum<=1048576:raise ValueError("Invalid event")
    raw=json.dumps(event,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()
    if len(raw)>maximum:raise ValueError("Event exceeds budget")
    return raw

def parse_event(fields,maximum=65536):
    raw=fields.get(b"event",fields.get("event"))
    if isinstance(raw,str):raw=raw.encode()
    if not isinstance(raw,bytes) or len(raw)>maximum:raise ValueError("Invalid event")
    value=json.loads(raw)
    event_bytes(value,maximum)
    return value

@dataclass(frozen=True)
class StreamEvent:
    identity:str
    payload:dict

class RedisStream:
    def __init__(self,redis,name,group,consumer,*,maximum=65536):
        self.redis=redis
        self.name=stream_name(name)
        self.group=stream_name(group)
        self.consumer=stream_name(consumer)
        event_bytes({},maximum)
        self.maximum=maximum
    def publish(self,event):
        return self.redis.xadd(self.name,{"event":event_bytes(event,self.maximum)})
    def ensure_group(self,start="0"):
        if start not in ("0","$"):raise ValueError("Invalid group start")
        try:self.redis.xgroup_create(self.name,self.group,id=start,mkstream=True)
        except Exception as exc:
            from redis.exceptions import ResponseError
            if not isinstance(exc,ResponseError) or not str(exc).startswith("BUSYGROUP"):raise
    def read(self,*,count=20,block=None,pending=False):
        if type(count) is not int or not 1<=count<=1000 or block is not None and (type(block) is not int or not 1<=block<=60000):raise ValueError("Invalid read budget")
        if type(pending) is not bool:raise TypeError("Expected boolean")
        raw=self.redis.xreadgroup(self.group,self.consumer,{self.name:"0" if pending else ">"},count=count,block=block)
        rows=[]
        for _,events in raw:
            for identity,fields in events:
                if isinstance(identity,bytes):identity=identity.decode("ascii")
                rows.append(StreamEvent(identity,parse_event(fields,self.maximum)))
        return tuple(rows)
    def ack(self,identity):
        if not isinstance(identity,str) or not re.fullmatch(r"[0-9]+-[0-9]+",identity):raise ValueError("Invalid stream ID")
        return bool(self.redis.xack(self.name,self.group,identity))
    def consume(self,handler,**options):
        results=[]
        for event in self.read(**options):
            result=sync_call(handler,event)
            if result is not True:raise RuntimeError("Handler did not acknowledge event")
            results.append((event.identity,self.ack(event.identity)))
        return tuple(results)
    def pending_summary(self):
        return self.redis.xpending(self.name,self.group)
    def length(self):
        return int(self.redis.xlen(self.name))
