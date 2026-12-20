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
