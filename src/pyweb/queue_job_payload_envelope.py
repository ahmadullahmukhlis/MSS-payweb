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
