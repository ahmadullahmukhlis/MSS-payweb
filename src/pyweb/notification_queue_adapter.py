import re
from .orm_tools import sync_call
from .cache_json_codec import canonical_cache_bytes
_NAME=re.compile(r"[A-Za-z0-9_.:-]{1,160}")
def _validate(channels,channel,delivery_id,recipient,message):
    if not isinstance(channel,str) or channel not in channels or not isinstance(delivery_id,str) or not _NAME.fullmatch(delivery_id):raise ValueError("Invalid delivery")
    return {"channel":channel,"delivery_id":delivery_id,"recipient":recipient,"message":message}
class NotificationJobs:
    def __init__(self,queue,channels,*,name="notification.send"):
        self.queue,self.channels,self.name=queue,dict(channels),name
        if not 1<=len(self.channels)<=100 or any(not isinstance(k,str) or not _NAME.fullmatch(k) or not callable(v) for k,v in self.channels.items()):raise ValueError("Invalid channels")
        queue.register(name,self.deliver)
    def deliver(self,payload):
        if not isinstance(payload,dict) or set(payload)!={"channel","delivery_id","recipient","message"}:raise ValueError("Invalid delivery envelope")
        data=validate_delivery(self,**payload)
        return sync_call(self.channels[data["channel"]],data["delivery_id"],data["recipient"],data["message"])
    def dispatch(self,channel,delivery_id,recipient,message,*,session=None,delay=0):
        if type(delay) is not int or not 0<=delay<=86400*365:raise ValueError("Invalid delivery delay")
        return self.queue.dispatch(self.name,validate_delivery(self,channel,delivery_id,recipient,message),delay=delay,session=session)


    def channel_names(self):
        return tuple(sorted(self.channels))

    def has_channel(self,channel):
        return isinstance(channel,str) and channel in self.channels

    def prepare(self,channel,delivery_id,recipient,message,*,max_bytes=65536):
        import json
        if not self.has_channel(channel) or not isinstance(delivery_id,str) or not 1<=len(delivery_id)<=160 or type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid delivery")
        payload=validate_delivery(self,channel,delivery_id,recipient,message)
        raw=json.dumps(payload,allow_nan=False,ensure_ascii=False,separators=(",",":"))
        if len(raw.encode("utf-8"))>max_bytes:raise ValueError("Notification exceeds budget")
        return json.loads(raw)

    def payload_size(self,payload):
        import json
        return len(json.dumps(payload,allow_nan=False,ensure_ascii=False,separators=(",",":")).encode("utf-8"))

    def dispatch_checked(self,channel,delivery_id,recipient,message,*,session=None,delay=0,max_bytes=65536):
        if type(delay) is not int or not 0<=delay<=2592000:raise ValueError("Invalid delay")
        payload=self.prepare(channel,delivery_id,recipient,message,max_bytes=max_bytes)
        return self.queue.dispatch(self.name,payload,delay=delay,session=session)

    def prepare_batch(self,entries,*,max_bytes=65536,max_total=1048576):
        if not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=100 or type(max_total) is not int or not 1<=max_total<=16777216:raise ValueError("Invalid batch")
        result=[];seen=set();total=0
        for entry in entries:
            if not isinstance(entry,dict) or set(entry)!={"channel","delivery_id","recipient","message"}:raise ValueError("Invalid delivery entry")
            payload=self.prepare(**entry,max_bytes=max_bytes)
            identity=payload["delivery_id"]
            if identity in seen:raise ValueError("Duplicate delivery ID")
            seen.add(identity);total+=self.payload_size(payload)
            if total>max_total:raise ValueError("Batch budget exceeded")
            result.append(payload)
        return tuple(result)

    def dispatch_batch(self,entries,*,session=None,delay=0,max_bytes=65536,max_total=1048576):
        if type(delay) is not int or not 0<=delay<=2592000:raise ValueError("Invalid delay")
        return tuple(self.queue.dispatch(self.name,p,delay=delay,session=session) for p in self.prepare_batch(entries,max_bytes=max_bytes,max_total=max_total))

    def batch_report(self,entries,**limits):
        from collections import Counter
        rows=self.prepare_batch(entries,**limits)
        return {"count":len(rows),"bytes":sum(self.payload_size(p) for p in rows),"channels":dict(Counter(p["channel"] for p in rows))}

    def deliver_checked(self,payload,*,max_bytes=65536):
        if not isinstance(payload,dict) or set(payload)!={"channel","delivery_id","recipient","message"}:raise ValueError("Invalid payload")
        return self.deliver(self.prepare(**payload,max_bytes=max_bytes))

    def require_channels(self,channels):
        if not isinstance(channels,(list,tuple)) or any(not self.has_channel(c) for c in channels):raise ValueError("Channel unavailable")
        return tuple(dict.fromkeys(channels))

def validate_delivery(adapter,channel,delivery_id,recipient,message):
    import json
    if not isinstance(channel,str) or channel not in adapter.channels or not isinstance(delivery_id,str) or not _NAME.fullmatch(delivery_id):raise ValueError("Invalid delivery")
    if not isinstance(recipient,str) or not 1<=len(recipient)<=512 or any(ord(c)<32 or ord(c)==127 for c in recipient):raise ValueError("Invalid recipient")
    try:raw=canonical_cache_bytes(message,maximum=32768)
    except (TypeError,RecursionError,UnicodeError):raise ValueError("Invalid notification message") from None
    return {"channel":channel,"delivery_id":delivery_id,"recipient":recipient,"message":json.loads(raw)}

def validate_entry(adapter,entry):
    if not isinstance(entry,dict) or set(entry)!={"channel","delivery_id","recipient","message"}:raise ValueError("Invalid entry")
    return validate_delivery(adapter,**entry)

def delivery_bytes(adapter,entry):
    import json
    return len(json.dumps(validate_entry(adapter,entry),ensure_ascii=False,separators=(",",":")).encode())

def prepare_deliveries(adapter,entries,*,max_total=1048576):
    if not isinstance(entries,(tuple,list)) or not 1<=len(entries)<=100 or type(max_total) is not int or not 1<=max_total<=16777216:raise ValueError("Invalid delivery batch")
    rows=[];seen=set();total=0
    for e in entries:
        row=validate_entry(adapter,e);identity=(row["channel"],row["delivery_id"])
        if identity in seen:raise ValueError("Duplicate delivery")
        seen.add(identity);total+=delivery_bytes(adapter,row)
        if total>max_total:raise ValueError("Delivery budget exceeded")
        rows.append(row)
    return tuple(rows)

def delivery_summary(adapter,entries,**limits):
    from collections import Counter
    rows=prepare_deliveries(adapter,entries,**limits)
    return {"count":len(rows),"channels":dict(Counter(r["channel"] for r in rows)),"bytes":sum(delivery_bytes(adapter,r) for r in rows)}

def dispatch_checked(adapter,entry,*,session=None,delay=0):
    if type(delay) is not int or not 0<=delay<=2592000:raise ValueError("Invalid delay")
    return adapter.dispatch(**validate_entry(adapter,entry),session=session,delay=delay)

def dispatch_authorized(adapter,entry,*,actor,authorize,session=None,delay=0):
    row=validate_entry(adapter,entry)
    if actor is None or not callable(authorize) or authorize(actor,row["channel"],row["recipient"]) is not True:raise PermissionError("Delivery denied")
    return dispatch_checked(adapter,row,session=session,delay=delay)

def dispatch_batch(adapter,entries,*,session,actor,authorize,delay=0,max_total=1048576):
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    rows=prepare_deliveries(adapter,entries,max_total=max_total)
    if actor is None or not callable(authorize) or any(authorize(actor,r["channel"],r["recipient"]) is not True for r in rows):raise PermissionError("Delivery denied")
    if type(delay) is not int or not 0<=delay<=2592000:raise ValueError("Invalid delay")
    return tuple(dispatch_checked(adapter,r,session=session,delay=delay) for r in rows)

def deliver_checked(adapter,entry):
    return adapter.deliver(validate_entry(adapter,entry))

def channel_inventory(adapter):
    return tuple(sorted(adapter.channels))

def scheduled_delivery_plan(adapter,entries,*,max_total=1048576):
    if not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=100:raise ValueError('Invalid batch')
    payloads=[];delays=[]
    for row in entries:
        if not isinstance(row,dict) or set(row)!={'channel','delivery_id','recipient','message','delay'} or type(row['delay']) is not int or not 0<=row['delay']<=2592000:raise ValueError('Invalid schedule')
        payloads.append({k:v for k,v in row.items() if k!='delay'});delays.append(row['delay'])
    return tuple({**v,'delay':d} for v,d in zip(adapter.prepare_batch(payloads,max_total=max_total),delays))

def scheduled_delivery_manifest(adapter,entries,**limits):
    import hashlib,json
    return tuple({'delivery_id':v['delivery_id'],'channel':v['channel'],'delay':v['delay'],'digest':hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False).encode()).hexdigest()} for v in scheduled_delivery_plan(adapter,entries,**limits))

def scheduled_delivery_report(adapter,entries,**limits):
    from collections import Counter
    rows=scheduled_delivery_plan(adapter,entries,**limits)
    return {'count':len(rows),'delays':dict(Counter(v['delay'] for v in rows)),'channels':dict(Counter(v['channel'] for v in rows))}

def scheduled_delivery_verify(adapter,entries,manifest,**limits):
    rows=scheduled_delivery_plan(adapter,entries,**limits)
    if not isinstance(manifest,(list,tuple)) or tuple(manifest)!=scheduled_delivery_manifest(adapter,rows,**limits):raise ValueError('Manifest mismatch')
    return rows

def scheduled_delivery_authorize(adapter,entries,*,actor,authorize,**limits):
    from .orm_tools import sync_call
    rows=scheduled_delivery_plan(adapter,entries,**limits)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,v['channel'],v['recipient']) is not True for v in rows):raise PermissionError('Delivery denied')
    return rows

def scheduled_delivery_dispatch(adapter,entries,*,session,actor,authorize,**limits):
    if not session.in_transaction():raise RuntimeError('Active transaction required')
    rows=scheduled_delivery_authorize(adapter,entries,actor=actor,authorize=authorize,**limits)
    return tuple(adapter.dispatch(**v,session=session) for v in rows)

def scheduled_delivery_dispatch_verified(adapter,entries,manifest,**options):
    rows=scheduled_delivery_verify(adapter,entries,manifest,max_total=options.get('max_total',1048576))
    return scheduled_delivery_dispatch(adapter,rows,**options)

def scheduled_delivery_delay_limit(adapter,entries,maximum,**limits):
    if type(maximum) is not int or maximum<0:raise ValueError('Invalid delay limit')
    rows=scheduled_delivery_plan(adapter,entries,**limits)
    if any(v['delay']>maximum for v in rows):raise ValueError('Delay exceeds policy')
    return rows

def scheduled_delivery_groups(adapter,entries,**limits):
    out={}
    for row in scheduled_delivery_plan(adapter,entries,**limits):out.setdefault(row['delay'],[]).append(row)
    return {k:tuple(v) for k,v in sorted(out.items())}

def scheduled_delivery_select(adapter,entries,*,through,**limits):
    if type(through) is not int or through<0:raise ValueError('Invalid delay')
    return tuple(v for v in scheduled_delivery_plan(adapter,entries,**limits) if v['delay']<=through)
