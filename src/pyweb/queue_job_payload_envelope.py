import json
from dataclasses import dataclass

@dataclass(frozen=True)
class JobPayload:
    name: str
    encoded: bytes
    @classmethod
    def build(cls,name,payload,*,maximum=65536):
        if not isinstance(name,str) or not name or len(name)>128 or not isinstance(payload,dict):
            raise ValueError("Invalid job")
        if type(maximum) is not int or maximum<1: raise ValueError("Invalid limit")
        encoded=json.dumps(payload,allow_nan=False,separators=(",",":"),ensure_ascii=False).encode()
        if len(encoded)>maximum: raise ValueError("Payload too large")
        return cls(name,encoded)
    def decode(self):
        return json.loads(self.encoded)

    def validate(self,*,maximum=65536):
        from .json_serialization import strict_loads
        if not isinstance(self.name,str) or not 1<=len(self.name)<=128 or any(ord(c)<32 or ord(c)==127 for c in self.name) or not isinstance(self.encoded,bytes) or type(maximum) is not int or not 1<=maximum<=1048576 or len(self.encoded)>maximum: raise ValueError('Invalid job envelope')
        value=strict_loads(self.encoded,max_bytes=maximum)
        if not isinstance(value,dict): raise ValueError('Expected object payload')
        return value

    def size(self):
        return len(self.encoded)

    def digest(self):
        import hashlib
        return hashlib.sha256(self.encoded).hexdigest()

    def with_payload(self,payload,*,maximum=65536):
        return JobPayload.build(self.name,payload,maximum=maximum)

    def select(self,fields,*,required=()):
        from .event_payload_projection import project_payload
        return self.with_payload(project_payload(self.validate(),fields,required=required))

    def require_fields(self,*fields):
        from .event_payload_projection import project_payload
        return project_payload(self.validate(),fields,required=fields)

    def as_dict(self):
        return {'name':self.name,'payload':self.validate()}

    @classmethod
    def from_dict(cls,document,*,maximum=65536):
        if not isinstance(document,dict) or set(document)!={'name','payload'}: raise ValueError('Invalid job document')
        result=cls.build(document['name'],document['payload'],maximum=maximum);result.validate(maximum=maximum)
        return result

    def to_json(self):
        return json.dumps(self.as_dict(),ensure_ascii=False,allow_nan=False,separators=(',',':'))

    @classmethod
    def from_json(cls,raw,*,maximum=65536):
        from .json_serialization import strict_loads
        if type(maximum) is not int or not 1<=maximum<=1048576: raise ValueError('Invalid byte budget')
        return cls.from_dict(strict_loads(raw,max_bytes=maximum+2048),maximum=maximum)

def job_envelope_inventory(jobs,*,max_jobs=100,max_bytes=1048576):
    from itertools import islice
    if type(max_jobs) is not int or not 1<=max_jobs<=1000 or type(max_bytes) is not int or not 1<=max_bytes<=16777216: raise ValueError('Invalid batch budget')
    rows=tuple(islice(jobs,max_jobs+1))
    if len(rows)>max_jobs or any(not isinstance(v,JobPayload) for v in rows): raise ValueError('Invalid jobs')
    if sum(v.size() for v in rows)>max_bytes: raise ValueError('Batch exceeds budget')
    for row in rows: row.validate(maximum=min(max_bytes,1048576))
    return rows

def job_envelope_identity(job):
    import hashlib
    job.validate();return hashlib.sha256(job.name.encode()+b'\x00'+job.encoded).hexdigest()

def job_envelope_unique(jobs,**limits):
    rows=job_envelope_inventory(jobs,**limits);seen=set();result=[]
    for row in rows:
        key=job_envelope_identity(row)
        if key not in seen: seen.add(key);result.append(row)
    return tuple(result)

def job_envelope_report(jobs,**limits):
    from collections import Counter
    rows=job_envelope_inventory(jobs,**limits)
    return {'count':len(rows),'bytes':sum(v.size() for v in rows),'handlers':dict(Counter(v.name for v in rows))}

def job_envelope_require_handlers(jobs,handlers,**limits):
    from itertools import islice
    if isinstance(handlers,(str,bytes)): raise ValueError('Invalid handlers')
    names=tuple(islice(handlers,1001))
    if len(names)>1000 or any(not isinstance(v,str) for v in names): raise ValueError('Invalid handlers')
    rows=job_envelope_inventory(jobs,**limits)
    if any(v.name not in names for v in rows): raise ValueError('Unknown handler')
    return rows

def job_envelope_group(jobs,**limits):
    result={}
    for job in job_envelope_inventory(jobs,**limits): result.setdefault(job.name,[]).append(job)
    return {k:tuple(v) for k,v in result.items()}

def job_envelope_documents(jobs,**limits):
    return tuple(v.as_dict() for v in job_envelope_inventory(jobs,**limits))

def job_envelope_from_documents(documents,*,max_jobs=100,max_bytes=1048576):
    from itertools import islice
    if type(max_jobs) is not int or not 1<=max_jobs<=1000 or type(max_bytes) is not int or not 1<=max_bytes<=16777216: raise ValueError('Invalid batch budget')
    rows=tuple(islice(documents,max_jobs+1))
    if len(rows)>max_jobs: raise ValueError('Too many jobs')
    return job_envelope_inventory((JobPayload.from_dict(v,maximum=min(max_bytes,1048576)) for v in rows),max_jobs=max_jobs,max_bytes=max_bytes)

def job_envelope_require_fields(jobs,fields,**limits):
    from itertools import islice
    if isinstance(fields,(str,bytes)): raise ValueError('Invalid fields')
    keys=tuple(islice(fields,101))
    if len(keys)>100 or any(not isinstance(k,str) for k in keys): raise ValueError('Invalid fields')
    rows=job_envelope_inventory(jobs,**limits)
    for row in rows:
        if not set(keys)<=row.validate().keys(): raise ValueError('Missing field')
    return rows

def job_envelope_authorized(jobs,*,actor,authorize,**limits):
    from .orm_tools import sync_call
    rows=job_envelope_inventory(jobs,**limits)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,row.name,row.validate()) is not True for row in rows): raise PermissionError('Dispatch denied')
    return rows
