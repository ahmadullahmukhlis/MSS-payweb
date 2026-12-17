import json

class AdmissionQueue:
    def __init__(self,queue,authorize,*,max_payload_bytes=65536):
        if not callable(authorize) or type(max_payload_bytes) is not int or max_payload_bytes<1:raise ValueError("Invalid admission policy")
        self.queue,self.authorize,self.max_payload_bytes=queue,authorize,max_payload_bytes
    def dispatch(self,actor,name,payload=None,*,delay=0,session=None):
        if not isinstance(name,str) or not name or type(delay) is not int or delay<0:raise ValueError("Invalid job request")
        if self.authorize(actor,name,payload) is not True:raise PermissionError("Job dispatch denied")
        raw=json.dumps(payload,allow_nan=False,separators=(",",":"))
        if len(raw.encode())>self.max_payload_bytes:raise ValueError("Payload exceeds budget")
        return self.queue.dispatch(name,json.loads(raw),delay=delay,session=session)

    def validate_request(self,name,delay=0):
        if not isinstance(name,str) or not 1<=len(name)<=200 or type(delay) is not int or delay<0:raise ValueError("Invalid job request")
        return name,delay

    def encode_payload(self,payload):
        raw=json.dumps(payload,allow_nan=False,separators=(",",":"))
        if len(raw.encode("utf-8"))>self.max_payload_bytes:raise ValueError("Payload exceeds budget")
        return raw

    def payload_size(self,payload):
        return len(self.encode_payload(payload).encode("utf-8"))

    def remaining_payload_bytes(self,payload):
        return self.max_payload_bytes-self.payload_size(payload)

    def prepare_dispatch(self,actor,name,payload=None,*,delay=0):
        self.validate_request(name,delay)
        normalized=json.loads(self.encode_payload(payload))
        if self.authorize(actor,name,normalized) is not True:raise PermissionError("Job dispatch denied")
        return {"name":name,"payload":normalized,"delay":delay}

    def dispatch_checked(self,actor,name,payload=None,*,delay=0,session=None):
        request=self.prepare_dispatch(actor,name,payload,delay=delay)
        return self.queue.dispatch(request["name"],request["payload"],delay=request["delay"],session=session)

    def prepare_batch(self,actor,jobs):
        if not isinstance(jobs,(list,tuple)) or not 1<=len(jobs)<=100:raise ValueError("Invalid job batch")
        prepared=[]
        for job in jobs:
            if not isinstance(job,dict) or "name" not in job or not set(job)<= {"name","payload","delay"}:raise ValueError("Invalid job request")
            prepared.append(self.prepare_dispatch(actor,job["name"],job.get("payload"),delay=job.get("delay",0)))
        return tuple(prepared)

    def dispatch_batch(self,actor,jobs,*,session=None):
        prepared=self.prepare_batch(actor,jobs)
        return tuple(self.dispatch_checked(actor,r["name"],r["payload"],delay=r["delay"],session=session) for r in prepared)

    def batch_report(self,actor,jobs):
        prepared=self.prepare_batch(actor,jobs)
        return {"count":len(prepared),"payload_bytes":sum(self.payload_size(r["payload"]) for r in prepared)}

    def with_payload_budget(self,maximum):
        return AdmissionQueue(self.queue,self.authorize,max_payload_bytes=maximum)
