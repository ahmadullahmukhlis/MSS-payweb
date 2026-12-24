import json
from copy import deepcopy
from .orm_tools import sync_call,savepoint
from .cache_json_codec import canonical_cache_bytes

def dispatch_batch(queue,items,*,session,max_jobs=100,max_total_bytes=16777216):
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    if type(max_jobs) is not int or not 1<=max_jobs<=1000 or type(max_total_bytes) is not int or not 1<=max_total_bytes<=67108864:raise ValueError("Invalid batch limit")
    prepared=[]
    total=0
    for name,payload,delay in items:
        if len(prepared)>=max_jobs:raise ValueError("Batch limit exceeded")
        if not isinstance(name,str) or name not in queue.handlers or type(delay) is not int or not 0<=delay<=365*86400:raise ValueError("Invalid job")
        try:
            canonical_cache_bytes(payload,maximum=65536)
            raw=json.dumps(payload,allow_nan=False)
            size=len(raw.encode("utf-8"))
        except (TypeError,ValueError,RecursionError,UnicodeError) as exc:raise ValueError("Invalid payload") from exc
        total+=size
        if size>65536 or total>max_total_bytes:raise ValueError("Payload budget exceeded")
        prepared.append((name,json.loads(raw),delay))
    return [queue.dispatch(name,payload,delay=delay,session=session) for name,payload,delay in prepared]

def validate_limits(max_jobs,max_payload_bytes,max_total_bytes):
    if type(max_jobs) is not int or not 1<=max_jobs<=1000 or type(max_payload_bytes) is not int or not 1<=max_payload_bytes<=65536 or type(max_total_bytes) is not int or not 1<=max_total_bytes<=16777216:raise ValueError("Invalid batch limits")
    return max_jobs,max_payload_bytes,max_total_bytes

def encode_payload(payload,*,max_bytes=65536):
    import json
    validate_limits(1,max_bytes,max_bytes)
    try:raw=canonical_cache_bytes(payload,maximum=max_bytes)
    except (TypeError,RecursionError,UnicodeError):raise ValueError("Invalid payload") from None
    if len(raw)>max_bytes:raise ValueError("Payload exceeds budget")
    return raw

def prepare_job(queue,name,payload,delay,*,max_payload_bytes=65536):
    import json
    if not isinstance(name,str) or name not in queue.handlers or type(delay) is not int or not 0<=delay<=2592000:raise ValueError("Invalid job")
    raw=encode_payload(payload,max_bytes=max_payload_bytes)
    return {"name":name,"payload":json.loads(raw),"delay":delay,"bytes":len(raw)}

def prepare_batch(queue,items,*,max_jobs=100,max_payload_bytes=65536,max_total_bytes=1048576):
    from itertools import islice
    validate_limits(max_jobs,max_payload_bytes,max_total_bytes)
    rows=[];total=0
    for item in islice(items,max_jobs+1):
        if len(rows)>=max_jobs:raise ValueError("Too many jobs")
        row=prepare_job(queue,*item,max_payload_bytes=max_payload_bytes);total+=row["bytes"]
        if total>max_total_bytes:raise ValueError("Batch exceeds budget")
        rows.append(row)
    return tuple(rows)

def batch_summary(rows):
    from collections import Counter
    rows=tuple(rows)
    return {"count":len(rows),"bytes":sum(r["bytes"] for r in rows),"handlers":dict(Counter(r["name"] for r in rows))}

def dispatch_checked(queue,items,*,session,**limits):
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    rows=prepare_batch(queue,items,**limits)
    return tuple(queue.dispatch(r["name"],r["payload"],delay=r["delay"],session=session) for r in rows)

def dispatch_authorized(queue,items,*,session,actor,authorize,**limits):
    if actor is None or not callable(authorize):raise PermissionError("Dispatch denied")
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    rows=prepare_batch(queue,items,**limits)
    if any(sync_call(authorize,actor,r["name"],deepcopy(r["payload"])) is not True for r in rows):raise PermissionError("Dispatch denied")
    return tuple(queue.dispatch(r["name"],r["payload"],delay=r["delay"],session=session) for r in rows)

def dispatch_report(queue,items,*,session,**limits):
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    rows=prepare_batch(queue,items,**limits)
    results=tuple(queue.dispatch(r["name"],r["payload"],delay=r["delay"],session=session) for r in rows)
    return {**batch_summary(rows),"results":results}

def delayed_jobs(rows):
    return tuple(r for r in rows if r["delay"]>0)

def require_registered_handlers(queue,names):
    from itertools import islice
    if isinstance(names,str):raise ValueError("Expected handler names")
    names=tuple(islice(names,1001))
    if len(names)>1000 or any(not isinstance(n,str) or n not in queue.handlers for n in names):raise ValueError("Unknown handler")
    return tuple(dict.fromkeys(names))


def batch_handler_policy(queue,allowed):
    return frozenset(require_registered_handlers(queue,allowed))


def prepare_allowed_batch(queue,items,*,allowed,**limits):
    policy=batch_handler_policy(queue,allowed);rows=prepare_batch(queue,items,**limits)
    if any(r['name'] not in policy for r in rows):raise PermissionError('Handler denied')
    return rows


def batch_delay_bounds(queue,items,**limits):
    rows=prepare_batch(queue,items,**limits);values=[r['delay'] for r in rows]
    return {'minimum':min(values,default=None),'maximum':max(values,default=None)}


def batch_payload_budget_remaining(queue,items,*,max_total_bytes=1048576,**limits):
    rows=prepare_batch(queue,items,max_total_bytes=max_total_bytes,**limits)
    return max_total_bytes-sum(r['bytes'] for r in rows)


def batch_require_nonempty(queue,items,**limits):
    rows=prepare_batch(queue,items,**limits)
    if not rows:raise ValueError('Empty job batch')
    return rows


def batch_plan_fingerprint(queue,items,**limits):
    from hashlib import sha256
    rows=prepare_batch(queue,items,**limits)
    return sha256(json.dumps(rows,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()).hexdigest()


def dispatch_batch_savepoint(queue,items,*,session,**limits):
    if not session.in_transaction():raise RuntimeError('Active transaction required')
    rows=prepare_batch(queue,items,**limits)
    with savepoint(session):return tuple(queue.dispatch(r['name'],r['payload'],delay=r['delay'],session=session) for r in rows)


def dispatch_allowed_savepoint(queue,items,*,session,allowed,**limits):
    if not session.in_transaction():raise RuntimeError('Active transaction required')
    rows=prepare_allowed_batch(queue,items,allowed=allowed,**limits)
    with savepoint(session):return tuple(queue.dispatch(r['name'],r['payload'],delay=r['delay'],session=session) for r in rows)


def dispatch_authorized_savepoint(queue,items,*,session,actor,authorize,**limits):
    from copy import deepcopy
    if actor is None or not callable(authorize):raise PermissionError('Dispatch denied')
    if not session.in_transaction():raise RuntimeError('Active transaction required')
    rows=prepare_batch(queue,items,**limits)
    if any(sync_call(authorize,actor,r['name'],deepcopy(r['payload'])) is not True for r in rows):raise PermissionError('Dispatch denied')
    with savepoint(session):return tuple(queue.dispatch(r['name'],r['payload'],delay=r['delay'],session=session) for r in rows)


def dispatch_fingerprint_savepoint(queue,items,*,session,expected,**limits):
    import hmac
    if not isinstance(expected,str) or len(expected)!=64:raise ValueError('Invalid fingerprint')
    rows=prepare_batch(queue,items,**limits);prepared=[(r['name'],r['payload'],r['delay']) for r in rows]
    if not hmac.compare_digest(batch_plan_fingerprint(queue,prepared,**limits),expected):raise ValueError('Batch plan changed')
    return dispatch_batch_savepoint(queue,prepared,session=session,**limits)
