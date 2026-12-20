import json

def checked_publish(publish,channel,event,payload,*,max_bytes=16384):
    if not callable(publish) or not isinstance(channel,str) or not channel or not isinstance(event,str) or not event:raise ValueError("Invalid publication")
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid byte limit")
    envelope={"event":event,"data":payload}
    raw=json.dumps(envelope,allow_nan=False,ensure_ascii=False,separators=(",",":")).encode()
    if len(raw)>max_bytes:raise ValueError("Broadcast payload exceeds limit")
    return publish(channel,json.loads(raw))

def validate_name(name):
    if not isinstance(name,str) or not 1<=len(name)<=160 or any(ord(c)<32 or ord(c)==127 for c in name):raise ValueError("Invalid publication name")
    return name

def encode_envelope(event,payload,*,max_bytes=16384):
    validate_name(event)
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid byte limit")
    raw=json.dumps({"event":event,"data":payload},allow_nan=False,ensure_ascii=False,separators=(",",":")).encode()
    if len(raw)>max_bytes:raise ValueError("Broadcast exceeds budget")
    return raw

def prepare_publication(channel,event,payload,*,max_bytes=16384):
    return validate_name(channel),json.loads(encode_envelope(event,payload,max_bytes=max_bytes))

def envelope_size(event,payload,*,max_bytes=16384):
    return len(encode_envelope(event,payload,max_bytes=max_bytes))

def decode_envelope(raw,*,max_bytes=16384):
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576 or not isinstance(raw,bytes) or len(raw)>max_bytes:raise ValueError("Invalid envelope")
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:raise ValueError("Duplicate field")
            result[k]=v
        return result
    def reject(v):raise ValueError("Nonfinite number")
    row=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=reject)
    if not isinstance(row,dict) or set(row)!={"event","data"}:raise ValueError("Invalid envelope fields")
    encode_envelope(row["event"],row["data"],max_bytes=max_bytes)
    return row

def prepare_batch(entries,*,max_bytes=16384,max_total=1048576):
    if not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=100 or type(max_total) is not int or max_total<1:raise ValueError("Invalid publication batch")
    rows=[];total=0
    for channel,event,payload in entries:
        channel=validate_name(channel);raw=encode_envelope(event,payload,max_bytes=max_bytes)
        total+=len(raw)
        if total>max_total:raise ValueError("Batch exceeds budget")
        rows.append((channel,json.loads(raw)))
    return tuple(rows)

def publish_batch(publish,entries,**limits):
    if not callable(publish):raise TypeError("Publisher required")
    return tuple(publish(channel,row) for channel,row in prepare_batch(entries,**limits))

def publish_authorized(publish,actor,channel,event,payload,*,authorize,max_bytes=16384):
    if not callable(publish):raise TypeError("Publisher required")
    channel,row=prepare_publication(channel,event,payload,max_bytes=max_bytes)
    if actor is None or authorize(actor,channel,event) is not True:raise PermissionError("Publication denied")
    return publish(channel,row)

def batch_report(entries,**limits):
    from collections import Counter
    rows=prepare_batch(entries,**limits)
    return {"count":len(rows),"channels":dict(Counter(c for c,r in rows)),"events":dict(Counter(r["event"] for c,r in rows))}

def envelope_digest(event,payload,*,max_bytes=16384):
    import hashlib
    return hashlib.sha256(encode_envelope(event,payload,max_bytes=max_bytes)).hexdigest()

def validate_strict_name(value,*,max_length=160):
    import re
    if type(max_length) is not int or not 1<=max_length<=160 or not isinstance(value,str) or not 1<=len(value)<=max_length or not re.fullmatch(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*",value):raise ValueError("Invalid name")
    return value

def encode_strict_envelope(event,payload,*,max_bytes=16384):
    validate_strict_name(event)
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid budget")
    raw=json.dumps({"event":event,"data":payload},allow_nan=False,ensure_ascii=False,separators=(",",":")).encode()
    if len(raw)>max_bytes:raise ValueError("Envelope exceeds budget")
    return raw

def prepare_event(channel,event,payload,**limits):
    validate_strict_name(channel);raw=encode_strict_envelope(event,payload,**limits)
    return {"channel":channel,"envelope":json.loads(raw),"bytes":len(raw)}

def event_digest(event,payload,**limits):
    import hashlib
    return hashlib.sha256(encode_strict_envelope(event,payload,**limits)).hexdigest()

def prepare_events(entries,*,max_bytes=16384,max_total=1048576):
    if not isinstance(entries,(tuple,list)) or not 1<=len(entries)<=100 or type(max_total) is not int or not 1<=max_total<=16777216:raise ValueError("Invalid batch")
    rows=[];total=0
    for entry in entries:
        row=prepare_event(*entry,max_bytes=max_bytes);total+=row["bytes"]
        if total>max_total:raise ValueError("Batch exceeds budget")
        rows.append(row)
    return tuple(rows)

def publication_summary(rows):
    from collections import Counter
    rows=tuple(rows)
    return {"count":len(rows),"bytes":sum(r["bytes"] for r in rows),"channels":dict(Counter(r["channel"] for r in rows))}

def publish_strict(publish,channel,event,payload,**limits):
    row=prepare_event(channel,event,payload,**limits)
    return publish(channel,row["envelope"])

def publish_strict_authorized(publish,channel,event,payload,*,actor,authorize,**limits):
    row=prepare_event(channel,event,payload,**limits)
    if actor is None or not callable(authorize) or authorize(actor,channel,event) is not True:raise PermissionError("Publication denied")
    return publish(channel,row["envelope"])

def publish_strict_batch(publish,entries,*,actor,authorize,**limits):
    rows=prepare_events(entries,**limits)
    if actor is None or not callable(authorize) or any(authorize(actor,r["channel"],r["envelope"]["event"]) is not True for r in rows):raise PermissionError("Publication denied")
    return tuple(publish(r["channel"],r["envelope"]) for r in rows)

def event_report(entries,**limits):
    return publication_summary(prepare_events(entries,**limits))
