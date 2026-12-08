import json,time
from .distributed import Broadcast

def publish_in_transaction(session,channel,payload):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    if not isinstance(channel,str) or not 1<=len(channel)<=160:raise ValueError("Invalid channel")
    raw=json.dumps(payload,allow_nan=False)
    if len(raw.encode())>65536:raise ValueError("Broadcast exceeds limit")
    return Broadcast.create(session,channel=channel,payload=raw,created=int(time.time())).id
