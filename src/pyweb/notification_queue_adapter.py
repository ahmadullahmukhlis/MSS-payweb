class NotificationJobs:
    def __init__(self,queue,channels,*,name="notification.send"):
        self.queue,self.channels,self.name=queue,dict(channels),name
        if not self.channels or any(not callable(v) for v in self.channels.values()):raise ValueError("Invalid channels")
        queue.register(name,self.deliver)
    def deliver(self,payload):
        channel=payload["channel"]
        return self.channels[channel](payload["delivery_id"],payload["recipient"],payload["message"])
    def dispatch(self,channel,delivery_id,recipient,message,*,session=None,delay=0):
        if channel not in self.channels or not isinstance(delivery_id,str) or not 1<=len(delivery_id)<=160:raise ValueError("Invalid delivery")
        return self.queue.dispatch(self.name,{"channel":channel,"delivery_id":delivery_id,"recipient":recipient,"message":message},delay=delay,session=session)

    def channel_names(self):
        return tuple(sorted(self.channels))

    def has_channel(self,channel):
        return isinstance(channel,str) and channel in self.channels

    def prepare(self,channel,delivery_id,recipient,message,*,max_bytes=65536):
        import json
        if not self.has_channel(channel) or not isinstance(delivery_id,str) or not 1<=len(delivery_id)<=160 or type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid delivery")
        payload={"channel":channel,"delivery_id":delivery_id,"recipient":recipient,"message":message}
        raw=json.dumps(payload,allow_nan=False,ensure_ascii=False,separators=(",",":"))
        if len(raw.encode("utf-8"))>max_bytes:raise ValueError("Notification exceeds budget")
        return json.loads(raw)

    def payload_size(self,payload):
        import json
        return len(json.dumps(payload,allow_nan=False,ensure_ascii=False,separators=(",",":")).encode("utf-8"))

    def dispatch_checked(self,channel,delivery_id,recipient,message,*,session=None,delay=0,max_bytes=65536):
        if type(delay) is not int or delay<0:raise ValueError("Invalid delay")
        payload=self.prepare(channel,delivery_id,recipient,message,max_bytes=max_bytes)
        return self.queue.dispatch(self.name,payload,delay=delay,session=session)

    def prepare_batch(self,entries,*,max_bytes=65536,max_total=1048576):
        if not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=100 or type(max_total) is not int or max_total<1:raise ValueError("Invalid batch")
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
        if type(delay) is not int or delay<0:raise ValueError("Invalid delay")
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

