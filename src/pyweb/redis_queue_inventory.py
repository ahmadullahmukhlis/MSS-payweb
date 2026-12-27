"""Bounded, atomic Redis job inventory for operational diagnostics.

This is an index window, not a stable pagination cursor. Concurrent updates
can change offsets between calls. Callers must authorize queue access.
"""
from .redis_job_queue import RedisQueue,_integer,_identity,_label
from .orm_tools import sync_call

_SCRIPT="""
local records=KEYS[1]
local mode,offset,limit=ARGV[1],tonumber(ARGV[2]),tonumber(ARGV[3])
local stamp=redis.call('TIME')
local now=tonumber(stamp[1])*1000+math.floor(tonumber(stamp[2])/1000)
local index=KEYS[2]
local rows=redis.call('ZRANGE',index,offset,offset+limit,'WITHSCORES')
local result={now,redis.call('ZCARD',index)}
for i=1,#rows,2 do
  local id,score=rows[i],tonumber(rows[i+1])
  local raw=redis.call('HGET',records,id)
  if not raw then return redis.error_reply('Missing job record') end
  local row=cjson.decode(raw)
  if mode=='pending' and row.state~='pending' or mode=='running' and row.state~='running'
     or mode=='terminal' and row.state~='completed' and row.state~='failed' and row.state~='cancelled' then
    return redis.error_reply('Inconsistent job index')
  end
  result[#result+1]={id,row.name,row.state,row.attempts,row.maximum,score}
end
return result
"""

_INDEX={"pending":1,"running":2,"terminal":3}
_STATES={"pending":{"pending"},"running":{"running"},"terminal":{"completed","failed","cancelled"}}


def _text(value):
    if isinstance(value,bytes):return value.decode("utf-8")
    return value


def queue_inventory(queue,*,state="pending",offset=0,limit=50):
    if not isinstance(queue,RedisQueue):raise TypeError("Expected RedisQueue")
    if not isinstance(state,str) or state not in _INDEX:raise ValueError("Invalid inventory state")
    _integer(offset,0,100000)
    _integer(limit,1,100)
    raw=queue.client.eval(_SCRIPT,2,queue.keys[0],queue.keys[_INDEX[state]],state,offset,limit)
    if not isinstance(raw,(tuple,list)) or not 2<=len(raw)<=limit+3:
        raise RuntimeError("Invalid inventory response")
    now,total=raw[:2]
    if any(type(v) is not int or not 0<=v<=2**53-1 for v in (now,total)) or len(raw)-2!=min(limit+1,max(0,total-offset)):
        raise RuntimeError("Invalid inventory bounds")
    items=[];seen=set();last=None
    for row in raw[2:]:
        if not isinstance(row,(tuple,list)) or len(row)!=6:raise RuntimeError("Invalid job metadata")
        identity,name,actual=map(_text,row[:3])
        if not isinstance(actual,str):raise RuntimeError('Invalid job state')
        _identity(identity);_label(name)
        attempt,maximum,score=row[3:]
        if (identity in seen or actual not in _STATES[state] or type(attempt) is not int or type(maximum) is not int
                or not 0<=attempt<=maximum<=100 or maximum<1 or type(score) is not int or not 0<=score<=2**53-1):
            raise RuntimeError("Invalid job metadata")
        order=(score,identity)
        if last is not None and order<=last:raise RuntimeError("Invalid index order")
        seen.add(identity);last=order
        item={"id":identity,"name":name,"state":actual,"attempts":attempt,"maximum":maximum}
        if state=="pending":item.update(available_ms=score,due=score<=now)
        elif state=="running":item.update(lease_until_ms=score,expired=score<=now)
        else:
            if score>now:raise RuntimeError('Future terminal timestamp')
            item['finished_ms']=score
        items.append(item)
    return {"timestamp_ms":now,"total":total,"items":items[:limit],
            "next_offset":offset+limit if len(items)>limit else None}


def authorized_inventory(queue,actor,authorize,**options):
    if not isinstance(queue,RedisQueue):raise TypeError('Expected RedisQueue')
    if options.get('state','pending') not in ('pending','running','terminal'):raise ValueError('Invalid inventory state')
    if set(options)-{'state','offset','limit'}:raise ValueError('Invalid inventory options')
    _integer(options.get('offset',0),0,100000)
    _integer(options.get('limit',50),1,100)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,queue.keys[0],options.get("state","pending")) is not True:
        raise PermissionError("Queue inventory denied")
    return queue_inventory(queue,**options)
