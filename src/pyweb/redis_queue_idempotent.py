"""Atomic idempotent enqueue for RedisQueue.

A key identifies one logical submission until its job record is purged.
The caller must scope keys by authenticated tenant/principal and operation.
This does not guarantee exactly-once handler execution.
"""
from dataclasses import dataclass
from hashlib import sha256
import json
import math
from .redis_job_queue import RedisQueue,_label,_integer

_ENQUEUE = """
local records,ready=KEYS[1],KEYS[2]
local id,digest=ARGV[1],ARGV[2]
local prior=redis.call('HGET',records,id)
if prior then
  local row=cjson.decode(prior)
  if row.submission_digest==digest then return 2 end
  return 0
end
local stamp=redis.call('TIME')
local now=tonumber(stamp[1])*1000+math.floor(tonumber(stamp[2])/1000)
local row={name=ARGV[3],payload=ARGV[4],state='pending',attempts=0,
           maximum=tonumber(ARGV[6]),submission_digest=digest}
redis.call('HSET',records,id,cjson.encode(row))
redis.call('ZADD',ready,now+tonumber(ARGV[5]),id)
return 1
"""


@dataclass(frozen=True)
class EnqueueReceipt:
    id:str
    created:bool


class SubmissionConflict(RuntimeError):
    pass


def _key(value):
    if not isinstance(value,str) or not 1<=len(value)<=512 or any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError("Invalid submission key")
    try:raw=value.encode("utf-8")
    except UnicodeError:raise ValueError("Invalid submission key") from None
    if len(raw)>1024:raise ValueError("Invalid submission key")
    return raw


def _payload(value,maximum):
    # Reject Python coercions and non-JSON objects; bound traversal before
    # serialization. Repeated non-cyclic references count toward the budget.
    nodes=0
    def visit(item,depth):
        nonlocal nodes
        nodes+=1
        if nodes>100000 or depth>64:raise ValueError("Payload complexity exceeded")
        if item is None or type(item) in (bool,int,str):return
        if type(item) is float and math.isfinite(item):return
        if type(item) is list:
            for element in item:visit(element,depth+1)
            return
        if type(item) is dict:
            for key,element in item.items():
                if type(key) is not str:raise ValueError("Expected JSON object keys")
                visit(key,depth+1)
                visit(element,depth+1)
            return
        raise ValueError("Expected JSON payload")
    visit(value,0)
    try:
        raw=json.dumps(value,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(",",":"))
        size=len(raw.encode("utf-8"))
    except (UnicodeError,ValueError,RecursionError):
        raise ValueError("Invalid JSON payload") from None
    if size>maximum:raise ValueError("Job payload too large")
    return raw


def dispatch_idempotent(queue,name,payload=None,*,key,delay=0):
    if not isinstance(queue,RedisQueue):raise TypeError("Expected RedisQueue")
    name=_label(name)
    if name not in queue.handlers:raise ValueError("Unknown job")
    key_bytes=_key(key)
    delay=_integer(delay,0,365*86400)*1000
    raw=_payload(payload,queue.max_bytes)
    identity=sha256(b"pyweb-redis-submission-v1\0"+key_bytes).hexdigest()[:32]
    digest=sha256(json.dumps([name,raw,delay,queue.max_attempts],
                            ensure_ascii=True,separators=(",",":")).encode()).hexdigest()
    result=queue.client.eval(_ENQUEUE,2,*queue.keys[:2],identity,digest,
                             name,raw,delay,queue.max_attempts)
    if type(result) is not int or result not in (0,1,2):
        raise RuntimeError("Invalid enqueue response")
    if result==0:raise SubmissionConflict("Submission key already used for another job")
    return EnqueueReceipt(identity,result==1)
