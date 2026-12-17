from pydantic import BaseModel
from typing import Callable

class JobContract:
    def __init__(self,queue,name,schema,handler,*,with_context=False):
        if not isinstance(schema,type) or not issubclass(schema,BaseModel):
            raise TypeError("Expected Pydantic model")
        if not callable(handler) or not name:
            raise ValueError("Invalid job contract")
        self.queue,self.name,self.schema=queue,name,schema
        def invoke(payload,*args):
            model=schema.model_validate(payload)
            return handler(model,*args)
        queue.register(name,invoke,with_context=with_context)
    def dispatch(self,payload,*,delay=0,session=None):
        model=self.schema.model_validate(payload)
        return self.queue.dispatch(self.name,model.model_dump(mode="json"),delay=delay,session=session)


    def validate_payload(self,payload):
        return self.schema.model_validate(payload)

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
