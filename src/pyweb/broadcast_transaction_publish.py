import json,time
from .distributed import Broadcast

def publish_in_transaction(session,channel,payload,*,clock=time.time,max_bytes=65536):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(c)<32 or ord(c)==127 for c in channel):raise ValueError("Invalid channel")
    if type(max_bytes) is not int or not 1<=max_bytes<=65536 or not callable(clock):raise ValueError("Invalid broadcast policy")
    raw=json.dumps(payload,allow_nan=False)
    if len(raw.encode())>max_bytes:raise ValueError("Broadcast exceeds limit")
    stamp=clock()
    if type(stamp) not in (int,float) or not 0<=stamp<2**63:raise ValueError("Invalid broadcast time")
    return Broadcast.create(session,channel=channel,payload=raw,created=int(stamp)).id

def validate_limits(max_events,max_total):
    if type(max_events) is not int or not 1<=max_events<=1000 or type(max_total) is not int or not 1<=max_total<=16777216:raise ValueError("Invalid batch limits")
    return max_events,max_total

def prepare_publication(channel,payload):
    import re
    if not isinstance(channel,str) or not 1<=len(channel)<=160 or not re.fullmatch(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*",channel):raise ValueError("Invalid channel")
    raw=json.dumps(payload,allow_nan=False)
    size=len(raw.encode())
    if size>65536:raise ValueError("Broadcast exceeds limit")
    return {"channel":channel,"payload":json.loads(raw),"bytes":size}

def prepare_batch(entries,*,max_events=100,max_total=1048576):
    from itertools import islice
    validate_limits(max_events,max_total);rows=[];total=0
    for entry in islice(entries,max_events+1):
        if len(rows)>=max_events:raise ValueError("Too many broadcasts")
        row=prepare_publication(*entry);total+=row["bytes"]
        if total>max_total:raise ValueError("Batch exceeds budget")
        rows.append(row)
    return tuple(rows)

def batch_summary(rows):
    from collections import Counter
    rows=tuple(rows)
    return {"count":len(rows),"bytes":sum(r["bytes"] for r in rows),"channels":dict(Counter(r["channel"] for r in rows))}

def require_transaction(session):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    return session

def publish_checked(session,channel,payload):
    require_transaction(session);row=prepare_publication(channel,payload)
    return publish_in_transaction(session,row["channel"],row["payload"])

def publish_batch(session,entries,**limits):
    require_transaction(session);rows=prepare_batch(entries,**limits)
    return tuple(publish_in_transaction(session,r["channel"],r["payload"]) for r in rows)

def publish_authorized(session,entries,*,actor,authorize,**limits):
    require_transaction(session);rows=prepare_batch(entries,**limits)
    if actor is None or not callable(authorize) or any(authorize(actor,r["channel"]) is not True for r in rows):raise PermissionError("Publication denied")
    return tuple(publish_in_transaction(session,r["channel"],r["payload"]) for r in rows)

def batch_report(entries,**limits):
    return batch_summary(prepare_batch(entries,**limits))

def publish_report(session,entries,**limits):
    require_transaction(session);rows=prepare_batch(entries,**limits)
    ids=tuple(publish_in_transaction(session,r["channel"],r["payload"]) for r in rows)
    return {**batch_summary(rows),"ids":ids}
