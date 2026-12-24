import json

def enqueue_events(queue,events,mapping,*,session,limit=100):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
    prepared=[]
    for name,payload in events:
        if len(prepared)>=limit:raise ValueError("Event limit exceeded")
        handler=mapping[name]
        if handler not in queue.handlers:raise ValueError("Unknown handler")
        raw=json.dumps({"event":name,"data":payload},allow_nan=False)
        if len(raw.encode())>65536:raise ValueError("Event too large")
        prepared.append((handler,json.loads(raw)))
    return [queue.dispatch(handler,payload,session=session) for handler,payload in prepared]

def validate_mapping(queue,mapping):
    if not isinstance(mapping,dict) or not 1<=len(mapping)<=1000 or any(not isinstance(n,str) or not n or not isinstance(h,str) or h not in queue.handlers for n,h in mapping.items()):raise ValueError("Invalid event mapping")
    return dict(mapping)

def encode_event(name,payload,*,max_bytes=65536):
    if not isinstance(name,str) or not 1<=len(name)<=160 or type(max_bytes) is not int or not 1<=max_bytes<=65536:raise ValueError("Invalid event")
    raw=json.dumps({"event":name,"data":payload},allow_nan=False,separators=(",",":"))
    if len(raw.encode())>max_bytes:raise ValueError("Event too large")
    return raw

def prepare_event(queue,name,payload,mapping,*,max_bytes=65536):
    mapping=validate_mapping(queue,mapping)
    if name not in mapping:raise ValueError("Unmapped event")
    return mapping[name],json.loads(encode_event(name,payload,max_bytes=max_bytes))

def prepare_events(queue,events,mapping,*,limit=100,max_bytes=65536,max_total=1048576):
    mapping=validate_mapping(queue,mapping)
    if type(limit) is not int or not 1<=limit<=1000 or type(max_total) is not int or max_total<1:raise ValueError("Invalid event budget")
    rows=[];total=0
    for name,payload in events:
        if len(rows)>=limit:raise ValueError("Event limit exceeded")
        if name not in mapping:raise ValueError("Unmapped event")
        raw=encode_event(name,payload,max_bytes=max_bytes);total+=len(raw.encode())
        if total>max_total:raise ValueError("Batch exceeds budget")
        rows.append((mapping[name],json.loads(raw)))
    return tuple(rows)

def prepared_summary(rows):
    from collections import Counter
    return {"count":len(rows),"handlers":dict(Counter(h for h,p in rows)),"events":dict(Counter(p["event"] for h,p in rows))}

def enqueue_checked(queue,events,mapping,*,session,**limits):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    rows=prepare_events(queue,events,mapping,**limits)
    return tuple(queue.dispatch(handler,payload,session=session) for handler,payload in rows)

def enqueue_report(queue,events,mapping,*,session,**limits):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    rows=prepare_events(queue,events,mapping,**limits)
    results=tuple(queue.dispatch(h,p,session=session) for h,p in rows)
    return {**prepared_summary(rows),"results":results}

def unmapped_events(names,mapping):
    if not isinstance(names,(tuple,list)) or len(names)>1000 or any(not isinstance(n,str) or not n for n in names):raise ValueError("Invalid event selection")
    return tuple(dict.fromkeys(n for n in names if n not in mapping))

def handler_events(queue,mapping):
    groups={}
    for name,handler in validate_mapping(queue,mapping).items():groups.setdefault(handler,[]).append(name)
    return {handler:tuple(names) for handler,names in groups.items()}

def require_mapping(queue,mapping,names):
    valid=validate_mapping(queue,mapping)
    if unmapped_events(names,valid):raise ValueError("Missing event route")
    return valid



def enqueue_atomic(queue,events,mapping,*,session,actor,authorize,limit=100,
                   max_bytes=65536,max_total=1048576):
    """Validate every event and authorize its route before inserting jobs.

    An insertion failure rolls back this batch's savepoint; the caller retains
    ownership of the outer transaction. The backend must support savepoints.
    """
    from .orm_tools import sync_call
    from .events_listener_payload_isolation import json_snapshot
    from itertools import islice
    if not session.in_transaction():
        raise RuntimeError("Transaction required")
    if actor is None or not callable(authorize):
        raise PermissionError("Event dispatch denied")
    if (type(limit) is not int or not 1<=limit<=1000
            or type(max_bytes) is not int or not 1<=max_bytes<=65536
            or type(max_total) is not int or not 1<=max_total<=16777216
            or isinstance(events,(str,bytes))):
        raise ValueError("Invalid event budget")
    mapping=validate_mapping(queue,mapping)
    rows=[]
    total=0
    for entry in islice(events,limit+1):
        if len(rows)>=limit:
            raise ValueError("Event limit exceeded")
        if not isinstance(entry,(list,tuple)) or len(entry)!=2:
            raise ValueError("Invalid event entry")
        name,payload=entry
        if not isinstance(name,str) or not 1<=len(name)<=160 or name not in mapping:
            raise ValueError("Unmapped event")
        value=json_snapshot({"event":name,"data":payload},max_bytes=max_bytes)
        total+=len(json.dumps(value,ensure_ascii=False,separators=(",",":")).encode("utf-8"))
        if total>max_total:
            raise ValueError("Batch exceeds budget")
        rows.append((mapping[name],value))
    for handler,value in rows:
        if sync_call(authorize,actor,value["event"],handler) is not True:
            raise PermissionError("Event dispatch denied")
    if not rows:
        return {"count":0,"bytes":0,"results":()}
    with session.begin_nested():
        results=tuple(queue.dispatch(handler,payload,session=session) for handler,payload in rows)
    return {**prepared_summary(rows),"bytes":total,"results":results}
