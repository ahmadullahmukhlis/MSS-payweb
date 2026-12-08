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
