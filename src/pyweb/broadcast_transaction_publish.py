import json,time
from .distributed import Broadcast

def publish_in_transaction(session,channel,payload,*,clock=time.time,max_bytes=65536):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(c)<32 or ord(c)==127 for c in channel):raise ValueError("Invalid channel")
    if type(max_bytes) is not int or not 1<=max_bytes<=65536 or not callable(clock):raise ValueError("Invalid broadcast policy")
    raw=json.dumps(payload,allow_nan=False)
    if len(raw.encode())>max_bytes:raise ValueError("Broadcast exceeds limit")
    stamp=clock()
    if type(stamp) not in (int,float) or not 0<=stamp<2**63:raise ValueError("Invalid broadcast time")
    return Broadcast.create(session,channel=channel,payload=raw,created=int(stamp)).id
