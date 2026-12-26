"""Bounded, idempotent Redis job batch admission.

The batch rejects all logical key conflicts before writing. Redis Lua is
atomic with respect to other clients, but does not roll back runtime errors;
use a dedicated, persistent Redis with correct key types and no eviction.
Keys must be scoped by the application. Purging a job ends its replay window.
"""
from dataclasses import dataclass
from hashlib import sha256
import json
from .redis_job_queue import RedisQueue,_label,_integer
from .redis_queue_idempotent import EnqueueReceipt,SubmissionConflict,_key,_payload

_BATCH = """
local records,ready=KEYS[1],KEYS[2]
local mode=ARGV[1]
local rows={}
local flags={}
local stamp=redis.call('TIME')
local now=tonumber(stamp[1])*1000+math.floor(tonumber(stamp[2])/1000)
-- Validate every existing record and pre-encode new records before writes.
local kind=redis.call('TYPE',ready)['ok']
if kind~='none' and kind~='zset' then return redis.error_reply('Invalid ready index') end
for i=2,#ARGV,6 do
  local id,digest=ARGV[i],ARGV[i+1]
  local prior=redis.call('HGET',records,id)
  if prior then
    local row=cjson.decode(prior)
    if row.submission_digest~=digest then return {0} end
    flags[#flags+1]=2
  else
    local row={name=ARGV[i+2],payload=ARGV[i+3],state='pending',attempts=0,
               maximum=tonumber(ARGV[i+5]),submission_digest=digest}
    rows[#rows+1]={id,cjson.encode(row),now+tonumber(ARGV[i+4])}
    flags[#flags+1]=1
  end
end
if mode=='apply' then
  for _,row in ipairs(rows) do
    redis.call('HSET',records,row[1],row[2])
    redis.call('ZADD',ready,row[3],row[1])
  end
end
return flags
"""


@dataclass(frozen=True)
class RedisSubmission:
    key:str
    name:str
    payload:object=None
    delay:int=0


def _prepare(queue,submissions,maximum,total_bytes):
    if not isinstance(queue,RedisQueue):raise TypeError("Expected RedisQueue")
    _integer(maximum,1,100)
    _integer(total_bytes,1,4194304)
    if not isinstance(submissions,(tuple,list)) or not 1<=len(submissions)<=maximum:
        raise ValueError("Invalid batch size")
    args=[];ids=[];seen=set();used=0
    for row in submissions:
        if not isinstance(row,RedisSubmission):raise ValueError("Invalid submission")
        name=_label(row.name)
        if name not in queue.handlers:raise ValueError("Unknown job")
        identity=sha256(b"pyweb-redis-submission-v1\0"+_key(row.key)).hexdigest()[:32]
        if identity in seen:raise ValueError("Duplicate submission key")
        seen.add(identity)
        delay=_integer(row.delay,0,365*86400)*1000
        raw=_payload(row.payload,min(queue.max_bytes,total_bytes-used))
        used+=len(raw.encode("utf-8"))
        digest=sha256(json.dumps([name,raw,delay,queue.max_attempts],
                              ensure_ascii=True,separators=(",",":")).encode()).hexdigest()
        ids.append(identity);args.extend((identity,digest,name,raw,delay,queue.max_attempts))
    return tuple(ids),tuple(args)


def _execute(queue,submissions,*,mode,maximum,total_bytes):
    ids,args=_prepare(queue,submissions,maximum,total_bytes)
    flags=queue.client.eval(_BATCH,2,*queue.keys[:2],mode,*args)
    if flags==[0] or flags==(0,):raise SubmissionConflict("Batch submission conflict")
    if not isinstance(flags,(list,tuple)) or len(flags)!=len(ids) or any(type(f) is not int or f not in (1,2) for f in flags):
        raise RuntimeError("Invalid Redis batch response")
    return tuple(EnqueueReceipt(identity,flag==1) for identity,flag in zip(ids,flags))


def preview_submissions(queue,submissions,*,maximum=100,total_bytes=1048576):
    """Return prospective receipts without reserving jobs or keys."""
    return _execute(queue,submissions,mode="preview",maximum=maximum,total_bytes=total_bytes)


def dispatch_batch(queue,submissions,*,maximum=100,total_bytes=1048576):
    """Recheck all keys and submit the batch using a single server-clock instant."""
    return _execute(queue,submissions,mode="apply",maximum=maximum,total_bytes=total_bytes)


def submission_summary(receipts):
    if not isinstance(receipts,(tuple,list)) or len(receipts)>100 or any(not isinstance(r,EnqueueReceipt) or type(r.created) is not bool for r in receipts):
        raise ValueError("Invalid receipts")
    if len({r.id for r in receipts})!=len(receipts):raise ValueError("Duplicate receipt")
    created=sum(r.created for r in receipts)
    return {"total":len(receipts),"created":created,"replayed":len(receipts)-created}
