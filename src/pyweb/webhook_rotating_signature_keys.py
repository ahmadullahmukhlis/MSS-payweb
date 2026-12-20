"""Verify a webhook against a named, configured key; does not claim replay IDs."""
from dataclasses import dataclass
from .webhook_replay_window import verify
import re

@dataclass(frozen=True)
class WebhookKey:
    secret: bytes
    starts: int
    ends: int

class RotatingWebhookKeys:
    def __init__(self,keys,*,tolerance=300):
        if not isinstance(keys,dict) or not 1<=len(keys)<=16 or type(tolerance) is not int or not 1<=tolerance<=3600:
            raise ValueError("Invalid rotation policy")
        for name,key in keys.items():
            if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",name) or not isinstance(key,WebhookKey) or not isinstance(key.secret,bytes) or len(key.secret)<32 or type(key.starts) is not int or type(key.ends) is not int or not 0<=key.starts<key.ends:
                raise ValueError("Invalid verification key")
        self.keys=dict(keys)
        self.tolerance=tolerance
    def verify(self,key_id,body,timestamp,signature,*,now):
        if not isinstance(key_id,str) or key_id not in self.keys or type(timestamp) is not int or type(now) is not int:
            return False
        key=self.keys[key_id]
        if not key.starts<=timestamp<key.ends or not key.starts<=now<key.ends: return False
        return verify(body,timestamp,signature,key.secret,now=now,tolerance=self.tolerance)
