import json

def dispatch_checked(queue,name,payload,*,max_bytes=65536,session=None):
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid payload limit")
    if name not in queue.handlers:raise ValueError("Unknown handler")
    raw=json.dumps(payload,allow_nan=False,separators=(",",":"))
    if len(raw.encode("utf-8"))>max_bytes:raise ValueError("Payload too large")
    return queue.dispatch(name,json.loads(raw),session=session)
