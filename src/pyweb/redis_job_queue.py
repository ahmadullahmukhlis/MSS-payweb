"""Redis-backed at-least-once queue with server-clock leases.

Use a dedicated Redis database with persistence and no-eviction configured.
All keys of one queue share a Redis Cluster hash slot. Handlers must be
idempotent; a lease is not a fencing token for external side effects.
"""
import json
import re
import secrets
from dataclasses import dataclass, field
from .orm_tools import sync_call

_SCRIPT = """
local records, ready, leased, terminal = KEYS[1], KEYS[2], KEYS[3], KEYS[4]
local op, id = ARGV[1], ARGV[2]
local clock = redis.call('TIME')
local now = tonumber(clock[1])*1000+math.floor(tonumber(clock[2])/1000)
local function load(key)
  local raw=redis.call('HGET',records,key)
  if raw then return cjson.decode(raw) end
end
local function save(key,row)
  redis.call('HSET',records,key,cjson.encode(row))
end
local function finish(key,row,state)
  row.state=state
  row.token=nil
  row.until_ms=nil
  redis.call('ZREM',leased,key)
  redis.call('ZREM',ready,key)
  redis.call('ZADD',terminal,now,key)
  save(key,row)
end
local function recover(limit)
  local ids=redis.call('ZRANGEBYSCORE',leased,'-inf',now,'LIMIT',0,limit)
  for _,key in ipairs(ids) do
    local row=load(key)
    if row and row.state=='running' then
      if row.attempts>=row.maximum then
        finish(key,row,'failed')
      else
        row.state='pending'
        row.token=nil
        row.until_ms=nil
        save(key,row)
        redis.call('ZREM',leased,key)
        redis.call('ZADD',ready,now,key)
      end
    else
      redis.call('ZREM',leased,key)
    end
  end
  return #ids
end
if op=='dispatch' then
  if redis.call('HEXISTS',records,id)==1 then return 0 end
  local row={name=ARGV[3],payload=ARGV[4],state='pending',attempts=0,maximum=tonumber(ARGV[6])}
  save(id,row)
  redis.call('ZADD',ready,now+tonumber(ARGV[5]),id)
  return 1
elseif op=='recover' then
  return recover(tonumber(ARGV[3]))
elseif op=='claim' then
  recover(tonumber(ARGV[5]))
  local ids=redis.call('ZRANGEBYSCORE',ready,'-inf',now,'LIMIT',0,1)
  if #ids==0 then return false end
  local key=ids[1]
  local row=load(key)
  if not row or row.state~='pending' then
    redis.call('ZREM',ready,key)
    return false
  end
  row.state='running'
  row.attempts=row.attempts+1
  row.token=ARGV[3]
  row.until_ms=now+tonumber(ARGV[4])
  save(key,row)
  redis.call('ZREM',ready,key)
  redis.call('ZADD',leased,row.until_ms,key)
  return {key,cjson.encode(row)}
elseif op=='metrics' then
  local oldest=redis.call('ZRANGE',ready,0,0,'WITHSCORES')
  local due=redis.call('ZCOUNT',ready,'-inf',now)
  local pending=redis.call('ZCARD',ready)
  local running=redis.call('ZCARD',leased)
  local finished=redis.call('ZCARD',terminal)
  local total=redis.call('HLEN',records)
  local expired=redis.call('ZCOUNT',leased,'-inf',now)
  local age=0
  if due>0 and #oldest==2 then age=math.max(0,now-tonumber(oldest[2])) end
  return {now,due,pending-due,running-expired,expired,finished,total,age}
elseif op=='stats' then
  return {redis.call('ZCARD',ready),redis.call('ZCARD',leased),redis.call('ZCARD',terminal),redis.call('HLEN',records)}
elseif op=='purge' then
  local ids=redis.call('ZRANGEBYSCORE',terminal,'-inf',now-tonumber(ARGV[3]),'LIMIT',0,tonumber(ARGV[4]))
  for _,key in ipairs(ids) do
    redis.call('HDEL',records,key)
    redis.call('ZREM',terminal,key)
  end
  return #ids
end
local row=load(id)
if not row then return 0 end
if op=='cancel' then
  if row.state~='pending' then return 0 end
  finish(id,row,'cancelled')
  return 1
elseif op=='retry' then
  if row.state~='failed' then return 0 end
  row.state='pending'
  row.attempts=0
  redis.call('ZREM',terminal,id)
  save(id,row)
  redis.call('ZADD',ready,now+tonumber(ARGV[3]),id)
  return 1
end
if row.state~='running' or row.token~=ARGV[3] or row.until_ms<=now then return 0 end
if op=='renew' then
  row.until_ms=now+tonumber(ARGV[4])
  save(id,row)
  redis.call('ZADD',leased,row.until_ms,id)
elseif op=='ack' then
  finish(id,row,'completed')
elseif op=='fail' then
  if row.attempts>=row.maximum then
    finish(id,row,'failed')
  else
    row.state='pending'
    row.token=nil
    row.until_ms=nil
    save(id,row)
    redis.call('ZREM',leased,id)
    redis.call('ZADD',ready,now+tonumber(ARGV[4]),id)
  end
else
  return redis.error_reply('Unknown queue operation')
end
return 1
"""


def _integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError("Invalid queue budget")
    return value


def _label(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}",value):
        raise ValueError("Invalid queue name")
    return value


def _identity(value):
    if not isinstance(value,str) or not re.fullmatch(r"[a-f0-9]{32}",value):
        raise ValueError("Invalid job identity")
    return value


def _token(value):
    if not isinstance(value,str) or not re.fullmatch(r"[a-f0-9]{64}",value):
        raise ValueError("Invalid job lease")
    return value


@dataclass(frozen=True)
class RedisJob:
    id: str
    name: str
    payload: object
    attempt: int
    token: str = field(repr=False)


class RedisQueue:
    def __init__(self,client,name="default",*,namespace="pyweb",max_attempts=3,lease_seconds=300,max_bytes=1048576):
        prefix=f"pyweb:queue:{{{_label(namespace)}:{_label(name)}}}"
        self.client=client
        self.keys=tuple(prefix+":"+k for k in ("records","ready","leased","terminal"))
        self.max_attempts=_integer(max_attempts,1,100)
        self.lease_ms=_integer(lease_seconds,1,86400)*1000
        self.max_bytes=_integer(max_bytes,1,1048576)
        self.handlers={}

    def _run(self,op,id="",*args):
        return self.client.eval(_SCRIPT,4,*self.keys,op,id,*args)

    @staticmethod
    def _validate_handler(name,handler):
        from inspect import iscoroutinefunction,isgeneratorfunction,isasyncgenfunction
        _label(name)
        if not callable(handler):raise TypeError("Expected job handler")
        for callback in (handler,getattr(handler,"__call__",None)):
            if iscoroutinefunction(callback) or isgeneratorfunction(callback) or isasyncgenfunction(callback):
                raise TypeError("Expected synchronous completed job handler")
    def register(self,name,handler):
        self._validate_handler(name,handler)
        self.handlers[name]=handler

    def register_many(self,handlers,*,replace=False):
        """Preflight a complete handler inventory before modifying registrations."""
        if not isinstance(handlers,dict) or not 1<=len(handlers)<=1000 or type(replace) is not bool:
            raise ValueError("Invalid handler inventory")
        prepared=dict(handlers)
        for name,handler in prepared.items():
            self._validate_handler(name,handler)
        if not replace and any(name in self.handlers for name in prepared):
            raise ValueError("Handler already registered")
        self.handlers.update(prepared)
        return len(prepared)

    def registered_names(self):
        """Return the registered job names in registration order."""
        return tuple(self.handlers)

    def has_handler(self,name):
        return _label(name) in self.handlers

    def unregister(self,name):
        """Remove a handler; callers must drain jobs that depend on it first."""
        name=_label(name)
        return self.handlers.pop(name,None) is not None

    def unregister_many(self,names,*,require_all=False):
        """Remove selected handlers; drain dependent jobs before calling."""
        if not isinstance(names,(list,tuple)) or len(names)>1000 or type(require_all) is not bool:
            raise ValueError("Invalid handler selection")
        names=tuple(_label(name) for name in names)
        if len(set(names))!=len(names):raise ValueError("Duplicate handler name")
        if require_all and any(name not in self.handlers for name in names):
            raise KeyError("Unknown handler")
        return {name:self.unregister(name) for name in names}

    def dispatch(self,name,payload=None,delay=0):
        _label(name)
        if name not in self.handlers:raise ValueError("Unknown job")
        delay=_integer(delay,0,365*86400)*1000
        from .redis_queue_idempotent import _payload
        raw=_payload(payload,self.max_bytes)
        identity=secrets.token_hex(16)
        if not self._mutation_result(self._run("dispatch",identity,name,raw,delay,self.max_attempts)):
            raise RuntimeError("Job identity collision")
        return identity

    def dispatch_many(self,jobs,*,max_bytes=1048576):
        """Submit validated jobs individually; transport failures may partially publish."""
        from .redis_queue_idempotent import _payload
        if not isinstance(jobs,(list,tuple)) or not 1<=len(jobs)<=100:
            raise ValueError("Invalid job selection")
        if type(max_bytes) is not int or not 1<=max_bytes<=100*1048576:
            raise ValueError("Invalid batch byte budget")
        prepared=[]
        total=0
        for item in jobs:
            if not isinstance(item,(list,tuple)) or len(item)!=3:
                raise ValueError("Invalid job specification")
            name,payload,delay=item
            name=_label(name)
            if name not in self.handlers:raise ValueError("Unknown job")
            delay=_integer(delay,0,365*86400)*1000
            raw=_payload(payload,self.max_bytes)
            total+=len(raw.encode("utf-8"))
            if total>max_bytes:raise ValueError("Job batch byte budget exceeded")
            prepared.append((secrets.token_hex(16),name,raw,delay))
        identities=[]
        for identity,name,raw,delay in prepared:
            if not self._mutation_result(self._run("dispatch",identity,name,raw,delay,self.max_attempts)):
                raise RuntimeError("Job identity collision")
            identities.append(identity)
        return tuple(identities)

    def dispatch_named(self,jobs,*,max_bytes=1048576):
        """Submit named jobs individually and correlate returned identities."""
        from collections.abc import Mapping
        if not isinstance(jobs,Mapping) or not 1<=len(jobs)<=100:
            raise ValueError("Invalid named job selection")
        entries=tuple(jobs.items())
        names=tuple(name for name,_ in entries)
        if any(not isinstance(name,str) or not name.strip() or len(name)>128 or
               any(ord(ch)<32 or ord(ch)==127 for ch in name) for name in names):
            raise ValueError("Invalid job record identifier")
        if len(set(names))!=len(names):raise ValueError("Duplicate job record identifier")
        identities=self.dispatch_many([job for _,job in entries],max_bytes=max_bytes)
        return dict(zip(names,identities,strict=True))

    def recover(self,*,limit=100):
        limit=_integer(limit,1,1000)
        result=self._run("recover","",limit)
        if type(result) is not int or not 0<=result<=limit:raise RuntimeError("Invalid recovery count")
        return result

    def claim(self,*,recovery_limit=100):
        token=secrets.token_hex(32)
        result=self._run("claim","",token,self.lease_ms,_integer(recovery_limit,1,1000))
        if result is None or result is False:return None
        if not isinstance(result,(tuple,list)) or len(result)!=2:
            raise RuntimeError("Invalid reservation response")
        identity,raw=result
        try:
            if isinstance(identity,bytes):identity=identity.decode("ascii")
            from .json_serialization import strict_loads
            from .redis_queue_idempotent import _payload
            def decode(value,maximum):
                return strict_loads(value,max_bytes=maximum,max_depth=64)
            # The JSON envelope includes the escaped payload string.
            row=decode(raw,6*1048576+4096)
            if not isinstance(row,dict) or row.get("state")!="running" or row.get("token")!=token:
                raise ValueError("Invalid reservation ownership")
            maximum=_integer(row["maximum"],1,100)
            attempt=_integer(row["attempts"],1,maximum)
            _integer(row["until_ms"],1,2**53-1)
            payload=decode(row["payload"],self.max_bytes)
            _payload(payload,self.max_bytes)
            return RedisJob(_identity(identity),_label(row["name"]),payload,attempt,token)
        except (ValueError,TypeError,KeyError,UnicodeError,RecursionError):
            # Do not expose payload or credential bytes in exceptions. The
            # reservation remains leased and will be recovered by the server.
            raise RuntimeError("Invalid reserved job") from None

    def _owned(self,op,job,*args):
        if not isinstance(job,RedisJob):raise TypeError("Expected claimed job")
        return self._mutation_result(self._run(op,_identity(job.id),_token(job.token),*args))

    def renew(self,job):
        return self._owned("renew",job,self.lease_ms)

    def acknowledge(self,job):
        return self._owned("ack",job)

    def fail(self,job,*,delay=0):
        return self._owned("fail",job,_integer(delay,0,365*86400)*1000)

    @staticmethod
    def _mutation_result(result):
        if type(result) is not int or result not in (0,1):
            raise RuntimeError("Invalid Redis mutation response")
        return result==1

    def cancel(self,id):
        return self._mutation_result(self._run("cancel",_identity(id)))

    def cancel_many(self,identities):
        """Cancel selected jobs individually; the batch is not atomic."""
        if not isinstance(identities,(list,tuple)) or len(identities)>100:
            raise ValueError("Invalid job selection")
        identities=tuple(_identity(identity) for identity in identities)
        if len(set(identities))!=len(identities):raise ValueError("Duplicate job identity")
        return {identity:self.cancel(identity) for identity in identities}

    def retry(self,id,*,confirmed=False,delay=0):
        if confirmed is not True:raise PermissionError("Retry confirmation required")
        return self._mutation_result(self._run("retry",_identity(id),_integer(delay,0,365*86400)*1000))

    def retry_many(self,delays,*,confirmed=False):
        """Retry selected jobs individually, with all input validated before mutation."""
        if confirmed is not True:raise PermissionError("Retry confirmation required")
        if not isinstance(delays,dict) or len(delays)>100:
            raise ValueError("Invalid job selection")
        entries=tuple((_identity(identity),_integer(delay,0,365*86400)) for identity,delay in delays.items())
        return {identity:self.retry(identity,confirmed=True,delay=delay) for identity,delay in entries}

    def status(self,id):
        return self._decode_status(self.client.hget(self.keys[0],_identity(id)))

    def status_many(self,identities,*,max_bytes=20*(6*1048576+4096)):
        """Read bounded job metadata without exposing payloads or lease tokens."""
        if not isinstance(identities,(list,tuple)) or len(identities)>20:
            raise ValueError("Invalid job selection")
        if type(max_bytes) is not int or not 1<=max_bytes<=20*(6*1048576+4096):
            raise ValueError("Invalid status byte budget")
        identities=tuple(_identity(identity) for identity in identities)
        if len(set(identities))!=len(identities):raise ValueError("Duplicate job identity")
        if not identities:return {}
        values=self.client.hmget(self.keys[0],identities)
        if not isinstance(values,(list,tuple)) or len(values)!=len(identities):
            raise RuntimeError("Invalid Redis status response")
        total=0
        for raw in values:
            if raw is None:continue
            if not isinstance(raw,(str,bytes)):raise RuntimeError("Invalid Redis status response")
            try:total+=len(raw.encode("utf-8")) if isinstance(raw,str) else len(raw)
            except UnicodeError:raise RuntimeError("Invalid Redis status response") from None
            if total>max_bytes:raise ValueError("Redis status byte budget exceeded")
        return {identity:self._decode_status(raw) for identity,raw in zip(identities,values,strict=True)}

    def status_named(self,jobs,*,max_bytes=20*(6*1048576+4096)):
        """Return job metadata keyed by caller record identifiers."""
        from collections.abc import Mapping
        if not isinstance(jobs,Mapping) or len(jobs)>100:
            raise ValueError("Invalid named job selection")
        entries=tuple(jobs.items())
        names=tuple(name for name,_ in entries)
        if any(not isinstance(name,str) or not name.strip() or len(name)>128 or
               any(ord(ch)<32 or ord(ch)==127 for ch in name) for name in names):
            raise ValueError("Invalid job record identifier")
        if len(set(names))!=len(names):raise ValueError("Duplicate job record identifier")
        prepared=tuple((name,_identity(identity)) for name,identity in entries)
        identities=tuple(dict.fromkeys(identity for _,identity in prepared))
        statuses=self.status_many(identities,max_bytes=max_bytes)
        return {name:None if statuses[identity] is None else dict(statuses[identity]) for name,identity in prepared}

    @staticmethod
    def _decode_status(raw):
        if raw is None:return None
        from .json_serialization import strict_loads
        try:
            row=strict_loads(raw,max_bytes=6*1048576+4096)
            if not isinstance(row,dict):raise ValueError("Invalid job record")
            name=_label(row["name"])
            state=row["state"]
            if state not in ("pending","running","completed","failed","cancelled"):
                raise ValueError("Invalid job state")
            maximum=_integer(row["maximum"],1,100)
            attempts=_integer(row["attempts"],0,maximum)
            return {"name":name,"state":state,"attempts":attempts,"maximum":maximum}
        except (ValueError,TypeError,KeyError,RecursionError):
            raise RuntimeError("Invalid stored job status") from None

    def stats(self):
        result=self._run("stats")
        if not isinstance(result,(list,tuple)) or len(result)!=4 or any(type(v) is not int or v<0 for v in result):
            raise RuntimeError("Invalid Redis statistics")
        return dict(zip(("pending","running","terminal","total"),result))

    def purge(self,*,older_than=86400,limit=100,confirmed=False):
        if confirmed is not True:raise PermissionError("Purge confirmation required")
        limit=_integer(limit,1,1000)
        result=self._run("purge","",_integer(older_than,0,365*86400)*1000,limit)
        if type(result) is not int or not 0<=result<=limit:raise RuntimeError("Invalid purge count")
        return result

    def work_once(self,*,retry_delay=0):
        _integer(retry_delay,0,365*86400)
        job=self.claim()
        if job is None:return None
        try:
            sync_call(self.handlers[job.name],job.payload,job)
        except Exception:
            return {"id":job.id,"outcome":"failed" if self.fail(job,delay=retry_delay) else "lease_lost"}
        return {"id":job.id,"outcome":"completed" if self.acknowledge(job) else "lease_lost"}


    def metrics(self):
        """Atomic server-clock metrics; does not recover or mutate jobs."""
        result=self._run("metrics")
        if not isinstance(result,(list,tuple)) or len(result)!=8 or any(type(v) is not int or v<0 for v in result):
            raise RuntimeError("Invalid Redis metrics")
        return dict(zip(("timestamp_ms","due","delayed","active","expired","terminal","total","oldest_due_ms"),result))
