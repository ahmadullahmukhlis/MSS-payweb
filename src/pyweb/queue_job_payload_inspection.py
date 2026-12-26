import json
from itertools import islice
from .queue import Job

def inspect_job(queue,identity,*,actor,authorize,include_payload=False,max_payload_bytes=65536,fields=None):
    if type(identity) is not int or not 1<=identity<2**63 or not callable(authorize) or type(include_payload) is not bool or type(max_payload_bytes) is not int or not 1<=max_payload_bytes<=1048576:raise ValueError("Invalid inspection policy")
    if fields is not None:
        if not include_payload or isinstance(fields,(str,bytes)):raise ValueError("Invalid projection")
        fields=tuple(islice(fields,101))
        if len(fields)>100 or any(not isinstance(n,str) or not 1<=len(n)<=200 for n in fields):raise ValueError("Invalid projection")
    from .orm_tools import sync_call
    if actor is None:return None
    with queue.db.transaction() as s:
        row=s.get(Job,identity)
        if row is None or sync_call(authorize,actor,row) is not True:return None
        result={"id":row.id,"name":row.name,"state":row.state,"attempts":row.attempts,"available":row.available}
        if include_payload:
            if len(row.payload.encode("utf-8"))>max_payload_bytes:raise ValueError("Payload exceeds inspection budget")
            payload=json.loads(row.payload)
            if fields is not None:
                if not isinstance(payload,dict):raise ValueError("Expected object payload")
                payload={n:payload[n] for n in fields if n in payload}
            result["payload"]=payload
        return result

def inspect_jobs(queue,identities,*,actor,authorize,limit=100):
    if type(limit) is not int or not 1<=limit<=1000 or not isinstance(identities,(list,tuple)) or len(identities)>limit or any(type(i) is not int or i<1 for i in identities) or len(set(identities))!=len(identities):raise ValueError("Invalid job selection")
    result=[]
    for identity in identities:
        item=inspect_job(queue,identity,actor=actor,authorize=authorize)
        if item is not None:result.append(item)
    return result

def job_exists(queue,identity,*,actor,authorize):
    return inspect_job(queue,identity,actor=actor,authorize=authorize) is not None

def job_state(queue,identity,*,actor,authorize):
    result=inspect_job(queue,identity,actor=actor,authorize=authorize)
    return result["state"] if result is not None else None

def job_attempts(queue,identity,*,actor,authorize):
    result=inspect_job(queue,identity,actor=actor,authorize=authorize)
    return result["attempts"] if result is not None else None

def job_ready(queue,identity,*,actor,authorize,now):
    if type(now) is not int or now<0:raise ValueError("Invalid clock")
    result=inspect_job(queue,identity,actor=actor,authorize=authorize)
    return result is not None and result["state"]=="pending" and result["available"]<=now

def job_state_counts(queue,identities,*,actor,authorize,limit=100):
    from collections import Counter
    return dict(Counter(r["state"] for r in inspect_jobs(queue,identities,actor=actor,authorize=authorize,limit=limit)))

def job_payload_size(queue,identity,*,actor,authorize):
    result=inspect_job(queue,identity,actor=actor,authorize=authorize,include_payload=True)
    return None if result is None else len(json.dumps(result["payload"],ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf-8"))

def select_payload_fields(queue,identity,fields,*,actor,authorize):
    if not isinstance(fields,(tuple,list)) or len(fields)>100 or any(not isinstance(f,str) or not f for f in fields) or len(set(fields))!=len(fields):raise ValueError("Invalid payload fields")
    result=inspect_job(queue,identity,actor=actor,authorize=authorize,include_payload=True)
    if result is None:return None
    payload=result["payload"]
    if not isinstance(payload,dict):raise ValueError("Object payload required")
    return {f:payload[f] for f in fields if f in payload}

def inspect_job_report(queue,identity,*,actor,authorize,now):
    if type(now) is not int or now<0:raise ValueError("Invalid clock")
    result=inspect_job(queue,identity,actor=actor,authorize=authorize)
    if result is None:return None
    return {**result,"ready":result["state"]=="pending" and result["available"]<=now,"seconds_until_available":max(0,result["available"]-now)}

def require_visible_job(queue,identity,*,actor,authorize):
    result=inspect_job(queue,identity,actor=actor,authorize=authorize)
    if result is None:raise LookupError("Job unavailable")
    return result
