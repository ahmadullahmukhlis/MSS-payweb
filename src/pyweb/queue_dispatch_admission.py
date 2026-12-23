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

    def validate_request(self,name,delay=0):
        if not isinstance(name,str) or not 1<=len(name)<=200 or any(ord(c)<32 or ord(c)==127 for c in name) or type(delay) is not int or not 0<=delay<=self.max_delay:raise ValueError("Invalid job request")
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
        if not self.authorize_snapshot and self.authorize(actor,name,payload) is not True:raise PermissionError("Job dispatch denied")
        raw=self.encode_payload(payload)
        normalized=json.loads(raw)
        if self.authorize_snapshot and self.authorize(actor,name,json.loads(raw)) is not True:raise PermissionError("Job dispatch denied")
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
        return tuple(self.queue.dispatch(r["name"],r["payload"],delay=r["delay"],session=session) for r in prepared)

    def batch_report(self,actor,jobs):
        prepared=self.prepare_batch(actor,jobs)
        return {"count":len(prepared),"payload_bytes":sum(self.payload_size(r["payload"]) for r in prepared)}

    def with_payload_budget(self,maximum):
        return AdmissionQueue(self.queue,self.authorize,max_payload_bytes=maximum,max_delay=self.max_delay,authorize_snapshot=self.authorize_snapshot)

    def with_delay_budget(self,maximum):
        return AdmissionQueue(self.queue,self.authorize,max_payload_bytes=self.max_payload_bytes,max_delay=maximum,authorize_snapshot=self.authorize_snapshot)

    def with_authorizer(self,authorize):
        return AdmissionQueue(self.queue,authorize,max_payload_bytes=self.max_payload_bytes,max_delay=self.max_delay,authorize_snapshot=self.authorize_snapshot)

    def restrict_names(self,names):
        if not isinstance(names,(list,tuple)) or not names or len(names)>100: raise ValueError("Invalid names")
        allowed=frozenset(self.validate_request(n)[0] for n in names)
        return self.with_authorizer(lambda actor,name,payload:name in allowed and self.authorize(actor,name,payload) is True)

    def require_snapshot(self):
        return AdmissionQueue(self.queue,self.authorize,max_payload_bytes=self.max_payload_bytes,max_delay=self.max_delay,authorize_snapshot=True)

    def with_payload_validator(self,validator):
        from .orm_tools import sync_call
        if not callable(validator): raise TypeError("Expected validator")
        return self.require_snapshot().with_authorizer(lambda actor,name,payload: self.authorize(actor,name,payload) is True and sync_call(validator,name,json.loads(json.dumps(payload,allow_nan=False))) is True)

    def prepare_bounded_batch(self,actor,jobs,*,maximum_bytes):
        if type(maximum_bytes) is not int or not 1<=maximum_bytes<=16777216: raise ValueError("Invalid aggregate budget")
        rows=self.prepare_batch(actor,jobs)
        if sum(self.payload_size(row["payload"]) for row in rows)>maximum_bytes: raise ValueError("Batch exceeds payload budget")
        return rows

    def dispatch_bounded_batch(self,actor,jobs,*,maximum_bytes,session=None):
        rows=self.prepare_bounded_batch(actor,jobs,maximum_bytes=maximum_bytes)
        return tuple(self.queue.dispatch(row["name"],row["payload"],delay=row["delay"],session=session) for row in rows)

    def dispatch_atomic_batch(self,actor,jobs,*,session):
        from .database_transactions import require_transaction
        rows=self.prepare_batch(actor,jobs)
        require_transaction(session)
        with session.begin_nested():
            return tuple(self.queue.dispatch(row["name"],row["payload"],delay=row["delay"],session=session) for row in rows)

    def prepare_named_payloads(self,actor,name,payloads,*,delay=0):
        from itertools import islice
        rows=tuple(islice(payloads,101))
        if not 1<=len(rows)<=100: raise ValueError("Invalid payload batch")
        return self.prepare_batch(actor,[{"name":name,"payload":v,"delay":delay} for v in rows])

    def dispatch_named_payloads(self,actor,name,payloads,*,delay=0,session=None):
        rows=self.prepare_named_payloads(actor,name,payloads,delay=delay)
        return tuple(self.queue.dispatch(row["name"],row["payload"],delay=row["delay"],session=session) for row in rows)
