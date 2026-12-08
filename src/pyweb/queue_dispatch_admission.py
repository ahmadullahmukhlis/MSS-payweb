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
