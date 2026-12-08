import json

def enqueue_events(queue,events,mapping,*,session,limit=100):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
    prepared=[]
    for name,payload in events:
        if len(prepared)>=limit:raise ValueError("Event limit exceeded")
        handler=mapping[name]
        if handler not in queue.handlers:raise ValueError("Unknown handler")
        raw=json.dumps({"event":name,"data":payload},allow_nan=False)
        if len(raw.encode())>65536:raise ValueError("Event too large")
        prepared.append((handler,json.loads(raw)))
    return [queue.dispatch(handler,payload,session=session) for handler,payload in prepared]
