import json

class AdmissionQueue:
    def __init__(self,queue,authorize,*,max_payload_bytes=65536,max_delay=365*86400,authorize_snapshot=False):
        if not callable(authorize) or type(max_payload_bytes) is not int or not 1<=max_payload_bytes<=16777216 or type(max_delay) is not int or not 0<=max_delay<=365*86400 or type(authorize_snapshot) is not bool:raise ValueError("Invalid admission policy")
        self.queue,self.authorize,self.max_payload_bytes=queue,authorize,max_payload_bytes
        self.max_delay,self.authorize_snapshot=max_delay,authorize_snapshot
    def dispatch(self,actor,name,payload=None,*,delay=0,session=None):
        if not isinstance(name,str) or not 1<=len(name)<=200 or any(ord(c)<32 or ord(c)==127 for c in name) or type(delay) is not int or not 0<=delay<=self.max_delay:raise ValueError("Invalid job request")
        if not self.authorize_snapshot and self.authorize(actor,name,payload) is not True:raise PermissionError("Job dispatch denied")
        try:raw=json.dumps(payload,allow_nan=False,separators=(",",":"))
        except (TypeError,ValueError,RecursionError) as exc:raise ValueError("Invalid payload") from exc
        if len(raw.encode())>self.max_payload_bytes:raise ValueError("Payload exceeds budget")
        snapshot=json.loads(raw)
        if self.authorize_snapshot and self.authorize(actor,name,json.loads(raw)) is not True:raise PermissionError("Job dispatch denied")
        return self.queue.dispatch(name,snapshot,delay=delay,session=session)
