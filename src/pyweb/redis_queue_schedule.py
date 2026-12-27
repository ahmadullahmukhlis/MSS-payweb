"""Review and atomically reschedule pending Redis jobs.

A plan compares exact current schedule scores, not just job IDs. The caller
must authorize access to this queue and each selected identity.
"""
from dataclasses import dataclass
import hashlib
import json
import hmac
from .redis_job_queue import RedisQueue,_identity,_integer

_SCRIPT="""
local records,ready=KEYS[1],KEYS[2]
local mode=ARGV[1]
local changes={}
for i=2,#ARGV,3 do
  local id,expected,replacement=ARGV[i],tonumber(ARGV[i+1]),tonumber(ARGV[i+2])
  local raw=redis.call('HGET',records,id)
  local score=redis.call('ZSCORE',ready,id)
  if not raw or not score then return 0 end
  local row=cjson.decode(raw)
  if row.state~='pending' or tonumber(score)~=expected then return 0 end
  changes[#changes+1]={id,replacement}
end
if mode=='apply' then
  for _,row in ipairs(changes) do redis.call('ZADD',ready,row[2],row[1]) end
end
return 1
"""

_SCORES="""
local out={}
for _,id in ipairs(ARGV) do
  local raw=redis.call('HGET',KEYS[1],id)
  local score=redis.call('ZSCORE',KEYS[2],id)
  if raw and score and cjson.decode(raw).state=='pending' then
    out[#out+1]=tonumber(score)
  else out[#out+1]=-1 end
end
return out
"""


@dataclass(frozen=True)
class ScheduleChange:
    id:str
    expected_ms:int
    available_ms:int


def _ids(queue,identities):
    if not isinstance(queue,RedisQueue):raise TypeError("Expected RedisQueue")
    if not isinstance(identities,(tuple,list)) or not 1<=len(identities)<=100:
        raise ValueError("Invalid job selection")
    ids=tuple(_identity(i) for i in identities)
    if len(set(ids))!=len(ids):raise ValueError("Duplicate job identity")
    return ids


def pending_schedule(queue,identities):
    ids=_ids(queue,identities)
    result=queue.client.eval(_SCORES,2,*queue.keys[:2],*ids)
    if not isinstance(result,(list,tuple)) or len(result)!=len(ids):
        raise RuntimeError("Invalid schedule response")
    if any(type(v) is not int or not -1<=v<=2**53-1 for v in result):
        raise RuntimeError("Invalid schedule response")
    return {i:None if v==-1 else v for i,v in zip(ids,result)}


def _plan(queue,changes,maximum_shift,maximum_total,direction='either'):
    if direction not in ('either','earlier','later'):raise ValueError('Invalid schedule direction')
    _integer(maximum_shift,0,365*86400000)
    _integer(maximum_total,0,100*365*86400000)
    if not isinstance(changes,(tuple,list)) or not 1<=len(changes)<=100 or any(not isinstance(c,ScheduleChange) for c in changes):
        raise ValueError("Invalid schedule plan")
    _ids(queue,[c.id for c in changes])
    total=0;rows=[]
    for c in changes:
        before=_integer(c.expected_ms,0,2**53-1)
        after=_integer(c.available_ms,0,2**53-1)
        if direction=='earlier' and after>before or direction=='later' and after<before:raise ValueError('Schedule direction denied')
        shift=abs(after-before);total+=shift
        if shift>maximum_shift or total>maximum_total:raise ValueError("Schedule shift exceeds budget")
        rows.append((c.id,before,after))
    return tuple(sorted(rows))


def _digest(queue,rows):
    return hashlib.sha256(json.dumps([queue.keys,rows],separators=(",",":")).encode()).hexdigest()


def _run(queue,rows,mode):
    result=queue.client.eval(_SCRIPT,2,*queue.keys[:2],mode,*(v for row in rows for v in row))
    if type(result) is not int or result not in (0,1):raise RuntimeError("Invalid reschedule response")
    return result==1


def review_schedule(queue,changes,*,maximum_shift=86400000,maximum_total=864000000,direction='either'):
    rows=_plan(queue,changes,maximum_shift,maximum_total,direction)
    return {"ready":_run(queue,rows,"preview"),"digest":_digest(queue,rows),"jobs":len(rows)}


def apply_schedule(queue,changes,*,digest,confirmed=False,maximum_shift=86400000,maximum_total=864000000,direction='either'):
    if confirmed is not True:raise PermissionError("Schedule confirmation required")
    rows=_plan(queue,changes,maximum_shift,maximum_total,direction)
    if not isinstance(digest,str) or len(digest)!=64 or not digest.isascii() or not hmac.compare_digest(digest,_digest(queue,rows)):
        raise ValueError("Schedule review mismatch")
    return _run(queue,rows,"apply")
