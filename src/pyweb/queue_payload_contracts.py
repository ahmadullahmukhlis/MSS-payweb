from pydantic import BaseModel
from typing import Callable
import re

class JobContract:
    def __init__(self,queue,name,schema,handler,*,with_context=False,strict=None):
        if not isinstance(schema,type) or not issubclass(schema,BaseModel):
            raise TypeError("Expected Pydantic model")
        if not callable(handler) or not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}",name) or type(with_context) is not bool or (strict is not None and type(strict) is not bool):
            raise ValueError("Invalid job contract")
        self.queue,self.name,self.schema,self.strict=queue,name,schema,strict
        def invoke(payload,*args):
            model=schema.model_validate(payload,strict=self.strict)
            return handler(model,*args)
        queue.register(name,invoke,with_context=with_context)
    def dispatch(self,payload,*,delay=0,session=None):
        if type(delay) is not int or not 0<=delay<=86400*365:raise ValueError("Invalid job delay")
        model=self.schema.model_validate(payload,strict=self.strict)
        data=model.model_dump(mode="json")
        return self.queue.dispatch(self.name,data,delay=delay,session=session)


    def validate_payload(self,payload):
        return self.schema.model_validate(payload,strict=self.strict)

    def serialize_payload(self,payload):
        return self.validate_payload(payload).model_dump(mode="json")

    def payload_schema(self):
        return self.schema.model_json_schema()

    def required_payload_fields(self):
        return tuple(name for name,field in self.schema.model_fields.items() if field.is_required())

    def prepare_job(self,payload):
        return (self.name,self.serialize_payload(payload))

    def prepare_jobs(self,payloads,*,maximum=100):
        from itertools import islice
        if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid group budget")
        if isinstance(payloads,(str,bytes,dict)):raise ValueError("Expected payload collection")
        payloads=list(islice(payloads,maximum+1))
        if not 1<=len(payloads)<=maximum:raise ValueError("Invalid group size")
        return [self.prepare_job(p) for p in payloads]

    def dispatch_at(self,payload,when,*,session=None):
        return self.queue.dispatch_at(self.name,when,self.serialize_payload(payload),session=session)

    def dispatch_batch(self,payloads,*,session=None,maximum=100):
        return self.queue.batch(self.prepare_jobs(payloads,maximum=maximum),session=session)

    def dispatch_chain(self,payloads,*,session=None,maximum=100):
        return self.queue.chain(self.prepare_jobs(payloads,maximum=maximum),session=session)

    def validate_bounded(self,payload,*,max_bytes=1048576):
        import json
        if type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid payload budget")
        result=self.serialize_payload(payload)
        if len(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8"))>max_bytes:
            raise ValueError("Job payload exceeds budget")
        return result

    def payload_fields(self):
        return tuple(self.schema.model_fields)

    def optional_payload_fields(self):
        required=set(self.required_payload_fields())
        return tuple(k for k in self.payload_fields() if k not in required)

    def payload_errors(self,payload):
        from pydantic import ValidationError
        try: self.validate_payload(payload)
        except ValidationError as exc: return tuple({'location':e['loc'],'type':e['type']} for e in exc.errors(include_input=False,include_context=False,include_url=False))
        return ()

    def payload_valid(self,payload):
        return not self.payload_errors(payload)

    def payload_invalid(self,payload):
        return not self.payload_valid(payload)

    def payload_size(self,payload):
        import json
        return len(json.dumps(self.serialize_payload(payload),ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8'))

    def payload_digest(self,payload):
        from .json_serialization import json_digest
        return json_digest(self.serialize_payload(payload))

    def prepare_bounded_job(self,payload,*,max_bytes=1048576):
        return self.name,self.validate_bounded(payload,max_bytes=max_bytes)

    def prepare_bounded_jobs(self,payloads,*,maximum=100,max_bytes=1048576):
        from itertools import islice
        if type(maximum) is not int or not 1<=maximum<=1000 or isinstance(payloads,(str,bytes,dict)): raise ValueError('Invalid group budget')
        rows=list(islice(payloads,maximum+1))
        if not 1<=len(rows)<=maximum: raise ValueError('Invalid group size')
        return [self.prepare_bounded_job(p,max_bytes=max_bytes) for p in rows]

    def dispatch_bounded_batch(self,payloads,*,maximum=100,max_bytes=1048576,session=None):
        jobs=self.prepare_bounded_jobs(payloads,maximum=maximum,max_bytes=max_bytes)
        return self.queue.batch(jobs,session=session)
