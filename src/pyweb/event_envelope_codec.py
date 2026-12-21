import json
from dataclasses import dataclass
from datetime import datetime,timezone
from uuid import uuid4
@dataclass(frozen=True)
class EventEnvelope:
    event_id:str
    name:str
    occurred_at:str
    payload_json:str
    @classmethod
    def build(cls,name,payload,*,now=None,maximum=65536):
        if not isinstance(name,str) or not name or len(name)>128 or not isinstance(payload,dict) or type(maximum) is not int or maximum<1: raise ValueError("Invalid event")
        now=now or datetime.now(timezone.utc)
        if now.utcoffset() is None: raise ValueError("Timezone required")
        encoded=json.dumps(payload,allow_nan=False,ensure_ascii=False,separators=(",",":"))
        if len(encoded.encode())>maximum: raise ValueError("Payload too large")
        return cls(uuid4().hex,name,now.astimezone(timezone.utc).isoformat(),encoded)
    def payload(self): return json.loads(self.payload_json)
    def as_dict(self): return {"id":self.event_id,"name":self.name,"occurred_at":self.occurred_at,"payload":self.payload()}

    def validate(self,*,maximum=65536):
        import re
        from .json_serialization import load_object
        if not isinstance(self.event_id,str) or not re.fullmatch(r'[a-f0-9]{32}',self.event_id) or not isinstance(self.name,str) or not 1<=len(self.name)<=128 or any(ord(c)<32 or ord(c)==127 for c in self.name): raise ValueError('Invalid envelope identity')
        if not isinstance(self.occurred_at,str) or len(self.occurred_at)>64 or datetime.fromisoformat(self.occurred_at).utcoffset() is None: raise ValueError('Invalid event time')
        load_object(self.payload_json,max_bytes=maximum)
        return self

    @classmethod
    def from_dict(cls,value,*,maximum=65536):
        from .json_serialization import dumps
        if not isinstance(value,dict) or set(value)!={'id','name','occurred_at','payload'} or not isinstance(value['payload'],dict): raise ValueError('Invalid envelope')
        return cls(value['id'],value['name'],value['occurred_at'],dumps(value['payload'])).validate(maximum=maximum)

    def to_json(self,*,maximum=65536):
        from .json_serialization import dumps
        return dumps(self.validate(maximum=maximum).as_dict())

    @classmethod
    def from_json(cls,raw,*,maximum=65536):
        from .json_serialization import load_object
        if type(maximum) is not int or not 1<=maximum<=1048576: raise ValueError('Invalid budget')
        return cls.from_dict(load_object(raw,max_bytes=maximum+4096),maximum=maximum)

    def occurred_datetime(self):
        self.validate()
        return datetime.fromisoformat(self.occurred_at).astimezone(timezone.utc)

    def payload_bytes(self):
        return len(self.payload_json.encode('utf-8'))

    def digest(self):
        from .json_serialization import json_digest
        return json_digest(self.validate().as_dict())

    def with_payload(self,payload,*,maximum=65536):
        return EventEnvelope.from_dict({**self.as_dict(),'payload':payload},maximum=maximum)

    def project(self,fields,*,required=()):
        from .event_payload_projection import project_payload
        return self.with_payload(project_payload(self.payload(),fields,required=required))

    def matches(self,name,event_id=None):
        return self.name==name and (event_id is None or self.event_id==event_id)
