"""Bulk pending cancellation and failed-job retries for RedisQueue.

Every selected row and its index membership are checked before the first
write. Redis scripts isolate commands from concurrent clients, not from
unexpected runtime errors. The caller must authorize the queue and IDs.
"""
from dataclasses import dataclass
from hashlib import sha256
import hmac
import json
from .redis_job_queue import RedisQueue,_identity,_integer

_SCRIPT="""
local records,ready,leased,terminal=KEYS[1],KEYS[2],KEYS[3],KEYS[4]
local mode=ARGV[1]
local clock=redis.call('TIME')
local now=tonumber(clock[1])*1000+math.floor(tonumber(clock[2])/1000)
local prepared={}
for i=2,#ARGV,4 do
  local id,action,attempt,delay=ARGV[i],ARGV[i+1],tonumber(ARGV[i+2]),tonumber(ARGV[i+3])
  local raw=redis.call('HGET',records,id)
  if not raw then return 0 end
  local row=cjson.decode(raw)
  if row.attempts~=attempt or redis.call('ZSCORE',leased,id) or row.token or row.until_ms then return 0 end
  local pending=redis.call('ZSCORE',ready,id)
  local finished=redis.call('ZSCORE',terminal,id)
  if action=='cancel' then
    if row.state~='pending' or not pending or finished then return 0 end
    row.state='cancelled'
  elseif action=='retry' then
    if row.state~='failed' or pending or not finished then return 0 end
    row.state='pending'
    row.attempts=0
  else return redis.error_reply('Invalid transition') end
  prepared[#prepared+1]={id,action,cjson.encode(row),now+delay}
end
if mode=='apply' then
  for _,entry in ipairs(prepared) do
    redis.call('HSET',records,entry[1],entry[3])
    if entry[2]=='cancel' then
      redis.call('ZREM',ready,entry[1])
      redis.call('ZADD',terminal,now,entry[1])
    else
      redis.call('ZREM',terminal,entry[1])
      redis.call('ZADD',ready,entry[4],entry[1])
    end
  end
end
return 1
"""


@dataclass(frozen=True)
class JobTransition:
    id:str
    action:str
    expected_attempt:int
    delay:int=0


def _plan(queue,changes,*,maximum_retry_delay=365*86400,maximum_cancellations=100,maximum_retries=100):
    _integer(maximum_retry_delay,0,365*86400)
    _integer(maximum_cancellations,0,100)
    _integer(maximum_retries,0,100)
    if not isinstance(queue,RedisQueue):raise TypeError("Expected RedisQueue")
    if not isinstance(changes,(tuple,list)) or not 1<=len(changes)<=100:
        raise ValueError("Invalid transition inventory")
    rows=[];seen=set()
    for row in changes:
        if not isinstance(row,JobTransition) or row.action not in ("cancel","retry"):
            raise ValueError("Invalid transition")
        identity=_identity(row.id)
        if identity in seen:raise ValueError("Duplicate job")
        seen.add(identity)
        attempt=_integer(row.expected_attempt,0,100)
        delay=_integer(row.delay,0,maximum_retry_delay)
        if row.action=="cancel" and delay!=0:raise ValueError("Cancellation has no delay")
        if row.action=="retry" and attempt==0:raise ValueError("Failed job requires an attempt")
        rows.append((identity,row.action,attempt,delay*1000))
    if sum(r[1]=='cancel' for r in rows)>maximum_cancellations or sum(r[1]=='retry' for r in rows)>maximum_retries:raise ValueError('Transition budget exceeded')
    return tuple(sorted(rows))


def _digest(queue,rows):
    return sha256(json.dumps([queue.keys,rows],separators=(",",":")).encode()).hexdigest()


def _run(queue,rows,mode):
    result=queue.client.eval(_SCRIPT,4,*queue.keys,mode,*(v for row in rows for v in row))
    if type(result) is not int or result not in (0,1):raise RuntimeError("Invalid transition response")
    return result==1


def review_transitions(queue,changes,**policy):
    rows=_plan(queue,changes,**policy)
    return {"ready":_run(queue,rows,"preview"),"digest":_digest(queue,rows),
            "cancel":sum(r[1]=="cancel" for r in rows),"retry":sum(r[1]=="retry" for r in rows)}


def apply_transitions(queue,changes,*,digest,confirmed=False,**policy):
    if confirmed is not True:raise PermissionError("Transition confirmation required")
    rows=_plan(queue,changes,**policy)
    if not isinstance(digest,str) or not digest.isascii() or not hmac.compare_digest(digest,_digest(queue,rows)):
        raise ValueError("Transition review mismatch")
    return _run(queue,rows,"apply")
