class QueuedListener:
    def __init__(self,queue,name,handler):
        if not isinstance(name,str) or not name or not callable(handler):raise ValueError("Invalid listener")
        self.queue,self.name=queue,name
        queue.register(name,handler)
    def dispatch(self,payload,*,session=None,delay=0):
        if type(delay) is not int or delay<0:raise ValueError("Invalid delay")
        return self.queue.dispatch(self.name,payload,session=session,delay=delay)
    def __call__(self,payload):
        return self.dispatch(payload)

def listener_payload(payload,*,maximum=1048576):
    import json
    if type(maximum) is not int or not 1<=maximum<=1048576: raise ValueError("Invalid payload budget")
    raw=json.dumps(payload,allow_nan=False,separators=(",",":"))
    if len(raw.encode())>maximum: raise ValueError("Payload exceeds budget")
    return json.loads(raw)

def listener_prepare(payload,*,delay=0,maximum=1048576):
    if type(delay) is not int or not 0<=delay<=86400: raise ValueError("Invalid delay")
    return {"payload":listener_payload(payload,maximum=maximum),"delay":delay}

def listener_dispatch_checked(listener,payload,*,session=None,**policy):
    row=listener_prepare(payload,**policy)
    return listener.dispatch(row["payload"],session=session,delay=row["delay"])

def listener_prepare_batch(payloads,*,maximum=100,maximum_bytes=1048576):
    from itertools import islice
    import json
    if type(maximum) is not int or not 1<=maximum<=1000 or type(maximum_bytes) is not int or not 1<=maximum_bytes<=16777216: raise ValueError("Invalid batch")
    rows=tuple(islice(payloads,maximum+1))
    if len(rows)>maximum: raise ValueError("Batch limit exceeded")
    result=tuple(listener_payload(p) for p in rows)
    if sum(len(json.dumps(p,separators=(",",":")).encode()) for p in result)>maximum_bytes: raise ValueError("Batch byte budget exceeded")
    return result

def listener_dispatch_batch(listener,payloads,*,session=None,delay=0,**limits):
    if type(delay) is not int or not 0<=delay<=86400: raise ValueError("Invalid delay")
    rows=listener_prepare_batch(payloads,**limits)
    return tuple(listener.dispatch(p,session=session,delay=delay) for p in rows)

def listener_dispatch_atomic(listener,payloads,*,session,delay=0,**limits):
    from .database_transactions import require_transaction
    rows=listener_prepare_batch(payloads,**limits)
    if type(delay) is not int or not 0<=delay<=86400: raise ValueError("Invalid delay")
    require_transaction(session)
    if session.new or session.dirty or session.deleted: raise RuntimeError("Flush pending changes first")
    with session.begin_nested(): return listener_dispatch_batch(listener,rows,session=session,delay=delay)

def listener_dispatch_authorized(listener,payload,*,actor,authorize,session=None,delay=0):
    from .orm_tools import sync_call
    row=listener_prepare(payload,delay=delay)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,listener.name,listener_payload(row["payload"])) is not True: raise PermissionError("Dispatch denied")
    return listener.dispatch(row["payload"],session=session,delay=delay)

def listener_dispatch_transformed(listener,payload,transform,**options):
    from .orm_tools import sync_call
    if not callable(transform): raise TypeError("Expected transform")
    return listener_dispatch_checked(listener,sync_call(transform,listener_payload(payload)),**options)

def listener_dispatch_if(listener,payload,predicate,**options):
    from .orm_tools import sync_call
    if not callable(predicate): raise TypeError("Expected predicate")
    row=listener_payload(payload);decision=sync_call(predicate,listener_payload(row))
    if type(decision) is not bool: raise TypeError("Expected boolean")
    return listener_dispatch_checked(listener,row,**options) if decision else None

def listener_dispatch_validated(listener,payload,schema,**options):
    from .events_handler_type_validation import dump_payload
    return listener_dispatch_checked(listener,dump_payload(schema,payload),**options)
