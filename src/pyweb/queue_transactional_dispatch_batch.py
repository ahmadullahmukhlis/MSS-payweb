import json

def dispatch_batch(queue,items,*,session,max_jobs=100,max_total_bytes=16777216):
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    if type(max_jobs) is not int or not 1<=max_jobs<=1000 or type(max_total_bytes) is not int or not 1<=max_total_bytes<=67108864:raise ValueError("Invalid batch limit")
    prepared=[]
    total=0
    for name,payload,delay in items:
        if len(prepared)>=max_jobs:raise ValueError("Batch limit exceeded")
        if not isinstance(name,str) or name not in queue.handlers or type(delay) is not int or not 0<=delay<=365*86400:raise ValueError("Invalid job")
        try:
            raw=json.dumps(payload,allow_nan=False)
            size=len(raw.encode("utf-8"))
        except (TypeError,ValueError,RecursionError) as exc:raise ValueError("Invalid payload") from exc
        total+=size
        if size>65536 or total>max_total_bytes:raise ValueError("Payload budget exceeded")
        prepared.append((name,json.loads(raw),delay))
    return [queue.dispatch(name,payload,delay=delay,session=session) for name,payload,delay in prepared]
