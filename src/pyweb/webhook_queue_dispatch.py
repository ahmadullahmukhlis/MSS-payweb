import json

class WebhookJobs:
    def __init__(self,queue,handlers,*,name="webhook.consume"):
        self.queue,self.handlers,self.name=queue,dict(handlers),name
        if not self.handlers or any(not callable(v) for v in self.handlers.values()):raise ValueError("Invalid webhook handlers")
        queue.register(name,self.consume)
    def consume(self,envelope):
        return self.handlers[envelope["source"]](envelope["event_id"],envelope["payload"])
    def enqueue_verified(self,source,event_id,payload,*,session=None):
        if source not in self.handlers or not isinstance(event_id,str) or not 1<=len(event_id)<=512:raise ValueError("Invalid event")
        if len(json.dumps(payload,allow_nan=False).encode())>1048576:raise ValueError("Event too large")
        return self.queue.dispatch(self.name,{"source":source,"event_id":event_id,"payload":payload},session=session)

    def sources(self):
        return tuple(self.handlers)

    def supports(self,source):
        return isinstance(source,str) and source in self.handlers

    def prepare_envelope(self,source,event_id,payload,*,maximum=1048576):
        if not self.supports(source) or not isinstance(event_id,str) or not 1<=len(event_id)<=512 or any(ord(c)<32 or ord(c)==127 for c in event_id) or type(maximum) is not int or not 1<=maximum<=1048576: raise ValueError("Invalid event envelope")
        raw=json.dumps(payload,allow_nan=False,separators=(",",":"))
        if len(raw.encode("utf-8"))>maximum: raise ValueError("Event too large")
        return {"source":source,"event_id":event_id,"payload":json.loads(raw)}

    def validate_envelope(self,envelope,**policy):
        if not isinstance(envelope,dict) or set(envelope)!={"source","event_id","payload"}: raise ValueError("Invalid envelope")
        return self.prepare_envelope(**envelope,**policy)

    def consume_checked(self,envelope):
        from .orm_tools import sync_call
        row=self.validate_envelope(envelope)
        return sync_call(self.handlers[row["source"]],row["event_id"],row["payload"])

    def enqueue_checked(self,source,event_id,payload,*,session=None,maximum=1048576):
        return self.queue.dispatch(self.name,self.prepare_envelope(source,event_id,payload,maximum=maximum),session=session)

    def prepare_batch(self,envelopes,*,maximum_bytes=1048576):
        if not isinstance(envelopes,(list,tuple)) or not 1<=len(envelopes)<=100 or type(maximum_bytes) is not int or not 1<=maximum_bytes<=16777216: raise ValueError("Invalid batch")
        rows=tuple(self.validate_envelope(e) for e in envelopes)
        if len({(r["source"],r["event_id"]) for r in rows})!=len(rows): raise ValueError("Duplicate event")
        if sum(len(json.dumps(r,separators=(",",":")).encode()) for r in rows)>maximum_bytes: raise ValueError("Batch exceeds budget")
        return rows

    def enqueue_batch(self,envelopes,*,session=None,maximum_bytes=1048576):
        rows=self.prepare_batch(envelopes,maximum_bytes=maximum_bytes)
        return tuple(self.queue.dispatch(self.name,row,session=session) for row in rows)

    def enqueue_authorized(self,source,event_id,payload,*,actor,authorize,session=None):
        from .orm_tools import sync_call
        row=self.prepare_envelope(source,event_id,payload)
        if actor is None or not callable(authorize) or sync_call(authorize,actor,source,event_id) is not True: raise PermissionError("Event denied")
        return self.queue.dispatch(self.name,row,session=session)

    def envelope_digest(self,envelope):
        import hashlib
        row=self.validate_envelope(envelope)
        return hashlib.sha256(json.dumps(row,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
