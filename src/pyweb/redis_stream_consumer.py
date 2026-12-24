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
    from .redis_broadcast import _invalid_constant,_unique_pairs,_finite_float
    value=json.loads(raw,parse_constant=_invalid_constant,object_pairs_hook=_unique_pairs,parse_float=_finite_float)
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


_ACK_OWNED = """
local rows=redis.call('XPENDING',KEYS[1],ARGV[1],ARGV[3],ARGV[3],1)
if #rows~=1 or rows[1][1]~=ARGV[3] or rows[1][2]~=ARGV[2] then return 0 end
return redis.call('XACK',KEYS[1],ARGV[1],ARGV[3])
"""


def stream_id(value):
    if isinstance(value,bytes):
        try:value=value.decode("ascii")
        except UnicodeError:raise ValueError("Invalid stream ID") from None
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]{1,20}-[0-9]{1,20}",value):
        raise ValueError("Invalid stream ID")
    first,second=map(int,value.split("-"))
    if max(first,second)>=2**64 or value!=f"{first}-{second}":
        raise ValueError("Invalid stream ID")
    return value


@dataclass(frozen=True)
class ReclaimedEvents:
    cursor:str
    events:tuple
    deleted:tuple


class RecoverableRedisStream(RedisStream):
    """Redis 7+ pending recovery; use a unique consumer name per worker.

    Reclaiming does not stop a previous handler. Handlers must be idempotent.
    Ownership checks do not protect against reusing the same consumer name.
    """
    def reclaim(self,*,minimum_idle_ms=60000,cursor="0-0",count=20):
        if (type(minimum_idle_ms) is not int or not 1<=minimum_idle_ms<=86400000
                or type(count) is not int or not 1<=count<=1000):
            raise ValueError("Invalid recovery policy")
        cursor=stream_id(cursor)
        result=self.redis.xautoclaim(self.name,self.group,self.consumer,
            min_idle_time=minimum_idle_ms,start_id=cursor,count=count)
        if not isinstance(result,(list,tuple)) or len(result) not in (2,3):
            raise ValueError("Invalid claim response")
        next_cursor=stream_id(result[0])
        rows=result[1]
        deleted=result[2] if len(result)==3 else ()
        if not isinstance(rows,(tuple,list)) or len(rows)>count or not isinstance(deleted,(tuple,list)) or len(deleted)>count*10:
            raise ValueError("Invalid claim inventory")
        events=tuple(StreamEvent(stream_id(identity),parse_event(fields,self.maximum)) for identity,fields in rows)
        removed=tuple(stream_id(identity) for identity in deleted)
        identities=[event.identity for event in events]+list(removed)
        if len(set(identities))!=len(identities):raise ValueError("Duplicate claim identity")
        return ReclaimedEvents(next_cursor,events,removed)

    def ack_owned(self,identity):
        return self.redis.eval(_ACK_OWNED,1,self.name,self.group,self.consumer,stream_id(identity))==1

    def consume_reclaimed(self,handler,**options):
        if not callable(handler):raise TypeError("Expected handler")
        page=self.reclaim(**options)
        outcomes=[]
        for event in page.events:
            if sync_call(handler,event) is not True:
                raise RuntimeError("Handler did not acknowledge event")
            outcomes.append((event.identity,self.ack_owned(event.identity)))
        return {"cursor":page.cursor,"outcomes":tuple(outcomes),"deleted":page.deleted}

    def consume(self,handler,**options):
        if not callable(handler):raise TypeError("Expected handler")
        outcomes=[]
        for event in self.read(**options):
            if sync_call(handler,event) is not True:
                raise RuntimeError("Handler did not acknowledge event")
            outcomes.append((event.identity,self.ack_owned(event.identity)))
        return tuple(outcomes)
