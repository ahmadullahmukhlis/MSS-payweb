from sqlalchemy import text
import json,re

def notify(session,channel,payload):
    if not isinstance(channel,str) or not re.fullmatch("[a-zA-Z_][a-zA-Z0-9_]{0,62}",channel):raise ValueError("Invalid channel")
    raw=json.dumps(payload,allow_nan=False,separators=(",",":"))
    if len(raw.encode())>7900:raise ValueError("Notification too large")
    if not session.in_transaction():raise RuntimeError("Transaction required")
    if session.get_bind().dialect.name!="postgresql":raise NotImplementedError("PostgreSQL required")
    session.execute(text("SELECT pg_notify(:channel,:payload)"),{"channel":channel,"payload":raw})

def notification_channel(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,62}",value): raise ValueError("Invalid channel")
    return value

def notification_encode(payload):
    raw=json.dumps(payload,allow_nan=False,separators=(",",":"))
    if len(raw.encode())>7900: raise ValueError("Notification too large")
    return raw

def notification_decode(raw):
    if not isinstance(raw,str) or len(raw.encode())>7900: raise ValueError("Invalid notification")
    def reject(value): raise ValueError("Invalid JSON constant")
    return json.loads(raw,parse_constant=reject)

def notification_envelope(event,payload,*,version=1):
    if not isinstance(event,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,127}",event) or type(version) is not int or version<1: raise ValueError("Invalid event")
    return notification_decode(notification_encode({"event":event,"version":version,"payload":payload}))

def notification_parse_envelope(raw):
    row=notification_decode(raw)
    if not isinstance(row,dict) or set(row)!={"event","version","payload"}: raise ValueError("Invalid envelope")
    return notification_envelope(row["event"],row["payload"],version=row["version"])

def notification_batch(entries,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid notification budget")
    rows=tuple(islice(entries,maximum+1))
    if len(rows)>maximum: raise ValueError("Too many notifications")
    return tuple((notification_channel(channel),notification_encode(payload)) for channel,payload in rows)

def notify_batch(session,entries,*,maximum=100):
    rows=notification_batch(entries,maximum=maximum)
    if not session.in_transaction(): raise RuntimeError("Transaction required")
    if session.get_bind().dialect.name!="postgresql": raise NotImplementedError("PostgreSQL required")
    for channel,payload in rows: session.execute(text("SELECT pg_notify(:channel,:payload)"),{"channel":channel,"payload":payload})
    return len(rows)

def notify_event(session,channel,event,payload,*,version=1):
    return notify_batch(session,[(channel,notification_envelope(event,payload,version=version))])

def notify_authorized(session,entries,*,actor,authorize,maximum=100):
    from .orm_tools import sync_call
    rows=notification_batch(entries,maximum=maximum)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,c) is not True for c,_ in rows): raise PermissionError("Notification denied")
    return notify_batch(session,((c,notification_decode(v)) for c,v in rows),maximum=maximum)

def notify_transaction(db,entries,*,maximum=100):
    rows=notification_batch(entries,maximum=maximum)
    with db.transaction() as session: return notify_batch(session,((c,notification_decode(v)) for c,v in rows),maximum=maximum)

def pg_event_registry(routes):
    if not isinstance(routes,dict) or not 1<=len(routes)<=1000:raise ValueError("Invalid routes")
    result={}
    for event,channel in routes.items():
        notification_envelope(event,None);result[event]=notification_channel(channel)
    return result

def pg_event_entry(routes,event,payload,*,version=1):
    routes=pg_event_registry(routes)
    if event not in routes:raise LookupError("Event not routed")
    return routes[event],notification_envelope(event,payload,version=version)

def pg_event_plan(routes,entries,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid limit")
    rows=tuple(islice(entries,maximum+1))
    if len(rows)>maximum:raise ValueError("Event budget exceeded")
    return tuple(pg_event_entry(routes,**r) for r in rows)

def pg_event_plan_bytes(plan):
    return sum(len(notification_encode(v).encode()) for _,v in plan)

def pg_event_plan_report(plan):
    from collections import Counter
    return {"events":len(plan),"channels":dict(Counter(c for c,_ in plan)),"bytes":pg_event_plan_bytes(plan)}

def pg_event_dispatch(session,routes,entries,*,maximum=100,max_bytes=1048576):
    plan=pg_event_plan(routes,entries,maximum=maximum)
    if type(max_bytes) is not int or max_bytes<1 or pg_event_plan_bytes(plan)>max_bytes:raise ValueError("Event byte budget exceeded")
    return notify_batch(session,plan,maximum=maximum)

def pg_event_authorized(session,routes,entries,*,actor,authorize,maximum=100):
    from .orm_tools import sync_call
    plan=pg_event_plan(routes,entries,maximum=maximum)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,c,v["event"]) is not True for c,v in plan):raise PermissionError("Notification denied")
    return notify_batch(session,plan,maximum=maximum)

def pg_event_route_changes(previous,current):
    a,b=map(pg_event_registry,(previous,current))
    return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"changed":tuple(k for k in a if k in b and a[k]!=b[k])}

def pg_event_decode_routed(routes,channel,raw):
    routes=pg_event_registry(routes);data=notification_parse_envelope(raw)
    if routes.get(data["event"])!=notification_channel(channel):raise ValueError("Unexpected event route")
    return data

def pg_event_consume(routes,channel,raw,handlers):
    from .orm_tools import sync_call
    data=pg_event_decode_routed(routes,channel,raw);key=(data["event"],data["version"])
    if key not in handlers or not callable(handlers[key]):raise LookupError("Handler unavailable")
    return sync_call(handlers[key],data["payload"])
