def dispatch_batch(queue,items,*,session,max_jobs=100):
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    if type(max_jobs) is not int or not 1<=max_jobs<=1000:raise ValueError("Invalid batch limit")
    import json
    prepared=[]
    for name,payload,delay in items:
        if len(prepared)>=max_jobs:raise ValueError("Batch limit exceeded")
        if name not in queue.handlers or type(delay) is not int or delay<0:raise ValueError("Invalid job")
        raw=json.dumps(payload,allow_nan=False)
        if len(raw.encode())>65536:raise ValueError("Payload too large")
        prepared.append((name,json.loads(raw),delay))
    return [queue.dispatch(name,payload,delay=delay,session=session) for name,payload,delay in prepared]
