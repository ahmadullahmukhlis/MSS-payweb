"""Application-facing Redis publishing with explicit channel and event authorization."""
import json,re
from .redis_broadcast import RedisBroadcast,NAME,MAX_BYTES

class ChannelPublisher:
    def __init__(self,transport,authorize):
        if not isinstance(transport,RedisBroadcast) or not callable(authorize):
            raise TypeError("Redis broadcast and policy required")
        self.transport,self.authorize=transport,authorize

    def publish(self,principal,channel,event,data):
        if not isinstance(channel,str) or not NAME.fullmatch(channel):
            raise ValueError("Invalid channel")
        if not isinstance(event,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.:-]{0,119}",event):
            raise ValueError("Invalid event name")
        if principal is None or self.authorize(principal,channel,event) is not True:
            raise PermissionError("Publication denied")
        payload={"event":event,"data":data}
        raw=json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()
        if len(raw)>MAX_BYTES-128:raise ValueError("Payload too large")
        return self.transport.publish(channel,payload)
