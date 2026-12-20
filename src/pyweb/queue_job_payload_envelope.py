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
