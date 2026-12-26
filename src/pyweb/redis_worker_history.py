"""Bounded Redis processing-attempt history, opt-in and best effort.

All writers share one server-clock ring of 1440 minute buckets per queue.
Recording is independent of job acknowledgement; lost or repeated samples
are possible. Failed means a handler failure, including retryable failures.
Runtime measures the processor call, including reservation and finalization.
"""
import logging
from time import monotonic_ns
from .redis_job_queue import RedisQueue,_integer
from .orm_tools import sync_call

OUTCOMES=("completed","failed","lease_lost","unknown")
FIELDS=(*OUTCOMES,"runtime_ms")
_RING="""
local key=KEYS[1]
local stamp=redis.call('TIME')
local minute=math.floor(tonumber(stamp[1])/60)
local fields={'completed','failed','lease_lost','unknown','runtime_ms'}
if ARGV[1]=='record' then
  local prefix=tostring(minute%1440)..':'
  if redis.call('HGET',key,prefix..'minute')~=tostring(minute) then
    redis.call('HSET',key,prefix..'minute',minute)
    for _,field in ipairs(fields) do redis.call('HSET',key,prefix..field,0) end
  end
  redis.call('HINCRBY',key,prefix..ARGV[2],1)
  redis.call('HINCRBY',key,prefix..'runtime_ms',ARGV[3])
  redis.call('EXPIRE',key,86400)
  return 1
end
local totals={0,0,0,0,0}
local populated=0
for m=minute-tonumber(ARGV[2])+1,minute do
  local prefix=tostring(m%1440)..':'
  if redis.call('HGET',key,prefix..'minute')==tostring(m) then
    populated=populated+1
    for i,field in ipairs(fields) do
      local value=tonumber(redis.call('HGET',key,prefix..field))
      if not value or value<0 then return redis.error_reply('Invalid history bucket') end
      totals[i]=totals[i]+value
    end
  end
end
return {minute,populated,totals[1],totals[2],totals[3],totals[4],totals[5]}
"""


class RedisWorkerHistory:
    def __init__(self,queue):
        if not isinstance(queue,RedisQueue):raise TypeError("Expected RedisQueue")
        self.queue=queue
        self.key=queue.keys[0].removesuffix(":records")+":history-v1"

    def record(self,outcome,runtime_ms):
        if outcome not in OUTCOMES:raise ValueError("Invalid worker outcome")
        _integer(runtime_ms,0,86400000)
        result=self.queue.client.eval(_RING,1,self.key,"record",outcome,runtime_ms)
        if type(result) is not int or result!=1:raise RuntimeError("Invalid history response")

    def report(self,*,minutes=60):
        _integer(minutes,1,1440)
        raw=self.queue.client.eval(_RING,1,self.key,"report",minutes)
        if not isinstance(raw,(tuple,list)) or len(raw)!=7 or any(type(v) is not int or not 0<=v<=2**53-1 for v in raw):
            raise RuntimeError("Invalid history response")
        end,populated,*totals=raw
        counts=dict(zip(OUTCOMES,totals[:4]))
        attempts=sum(counts.values())
        runtime=totals[4]
        if populated>minutes or populated>attempts or runtime>attempts*86400000 or attempts and not populated:
            raise RuntimeError("Inconsistent history response")
        return {"minutes":minutes,"end_minute":end,"observed_minutes":populated,
                "counts":counts,"attempts":attempts,"runtime_ms":runtime,
                "average_runtime_ms":round(runtime/attempts,2) if attempts else None,
                "attempts_per_minute":round(attempts/minutes,2)}


def observed_processor(queue,processor=None,*,clock=monotonic_ns):
    history=RedisWorkerHistory(queue)
    fn=queue.work_once if processor is None else processor
    if not callable(fn) or not callable(clock):raise TypeError("Expected worker and clock")
    def record(start,outcome):
        try:
            elapsed=clock()-start
            if type(elapsed) is not int or elapsed<0:raise ValueError("Invalid worker clock")
            history.record(outcome,elapsed//1000000)
        except Exception:
            logging.getLogger(__name__).warning("Redis worker history sample unavailable")
    def process(*,retry_delay):
        start=clock()
        try:result=sync_call(fn,retry_delay=retry_delay)
        except Exception:
            record(start,"unknown")
            raise
        if result is not None:
            outcome=result.get("outcome") if isinstance(result,dict) else None
            record(start,outcome if outcome in OUTCOMES[:3] else "unknown")
        return result
    return process
