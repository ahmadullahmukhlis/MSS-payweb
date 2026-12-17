import json,time
from .distributed import Broadcast

def publish_in_transaction(session,channel,payload):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    if not isinstance(channel,str) or not 1<=len(channel)<=160:raise ValueError("Invalid channel")
    raw=json.dumps(payload,allow_nan=False)
    if len(raw.encode())>65536:raise ValueError("Broadcast exceeds limit")
    return Broadcast.create(session,channel=channel,payload=raw,created=int(time.time())).id

def validate_channel(channel):
    if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(c)<32 or ord(c)==127 for c in channel):raise ValueError("Invalid channel")
    return channel

def encode_payload(payload,*,max_bytes=65536):
    if type(max_bytes) is not int or not 1<=max_bytes<=65536:raise ValueError("Invalid byte limit")
    raw=json.dumps(payload,allow_nan=False)
    if len(raw.encode())>max_bytes:raise ValueError("Broadcast exceeds limit")
    return raw

def prepare_broadcast(channel,payload,*,max_bytes=65536):
    return {"channel":validate_channel(channel),"payload":encode_payload(payload,max_bytes=max_bytes)}

def prepare_batch(entries,*,max_bytes=65536,max_total=1048576):
    if not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=100 or type(max_total) is not int or max_total<1:raise ValueError("Invalid broadcast batch")
    result=[];total=0
    for entry in entries:
        if not isinstance(entry,(list,tuple)) or len(entry)!=2:raise ValueError("Invalid entry")
        row=prepare_broadcast(*entry,max_bytes=max_bytes);total+=len(row["payload"].encode())
        if total>max_total:raise ValueError("Batch exceeds budget")
        result.append(row)
    return tuple(result)

def require_transaction(session):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    return session

def publish_checked(session,channel,payload,*,max_bytes=65536):
    require_transaction(session)
    row=prepare_broadcast(channel,payload,max_bytes=max_bytes)
    return Broadcast.create(session,**row,created=int(time.time())).id

def publish_batch(session,entries,*,max_bytes=65536,max_total=1048576):
    require_transaction(session);rows=prepare_batch(entries,max_bytes=max_bytes,max_total=max_total);created=int(time.time())
    return tuple(Broadcast.create(session,**row,created=created).id for row in rows)

def batch_summary(rows):
    from collections import Counter
    return {"count":len(rows),"channels":dict(Counter(r["channel"] for r in rows)),"bytes":sum(len(r["payload"].encode()) for r in rows)}

def publish_authorized(session,actor,channel,payload,*,authorize,max_bytes=65536):
    validate_channel(channel)
    if actor is None or not callable(authorize) or authorize(actor,channel) is not True:raise PermissionError("Publish denied")
    return publish_checked(session,channel,payload,max_bytes=max_bytes)

def publish_report(session,entries,*,max_bytes=65536,max_total=1048576):
    require_transaction(session);rows=prepare_batch(entries,max_bytes=max_bytes,max_total=max_total);created=int(time.time())
    ids=tuple(Broadcast.create(session,**row,created=created).id for row in rows)
    return {"ids":ids,**batch_summary(rows)}

