import hashlib
import json
from sqlalchemy import String,Text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model

class InboxEvent(Model):
    __tablename__="pyweb_webhook_inbox"
    key:Mapped[str]=mapped_column(String(64),primary_key=True)
    digest:Mapped[str]=mapped_column(String(64))
    source:Mapped[str]=mapped_column(String(100))

def consume(session,source,event_id,payload,handler):
    if not isinstance(source,str) or not 1<=len(source)<=100 or not isinstance(event_id,str) or not 1<=len(event_id)<=512:raise ValueError("Invalid event identity")
    key=hashlib.sha256(json.dumps([source,event_id]).encode()).hexdigest()
    raw=json.dumps(payload,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
    if len(raw)>1048576:raise ValueError("Event too large")
    digest=hashlib.sha256(raw).hexdigest()
    existing=session.get(InboxEvent,key)
    if existing:
        if existing.digest!=digest:raise ValueError("Event content changed")
        return False
    try:
        with session.begin_nested():
            session.add(InboxEvent(key=key,digest=digest,source=source))
            session.flush()
    except IntegrityError:
        existing=session.get(InboxEvent,key,populate_existing=True)
        if existing is None:raise
        if existing.digest!=digest:raise ValueError("Event content changed") from None
        return False
    handler(session,payload)
    return True

def inbox_identity(source,event_id):
    if not isinstance(source,str) or not 1<=len(source)<=100 or not isinstance(event_id,str) or not 1<=len(event_id)<=512: raise ValueError("Invalid event identity")
    return hashlib.sha256(json.dumps([source,event_id]).encode()).hexdigest()

def inbox_payload_digest(payload):
    raw=json.dumps(payload,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
    if len(raw)>1048576: raise ValueError("Event too large")
    return hashlib.sha256(raw).hexdigest()

def inbox_status(session,source,event_id,payload):
    key=inbox_identity(source,event_id); digest=inbox_payload_digest(payload)
    row=session.get(InboxEvent,key)
    return "new" if row is None else "duplicate" if row.digest==digest else "conflict"

def inbox_require_consistent(session,source,event_id,payload):
    status=inbox_status(session,source,event_id,payload)
    if status=="conflict": raise ValueError("Event content changed")
    return status

def inbox_consume_atomic(session,source,event_id,payload,handler):
    from .orm_tools import sync_call
    if not callable(handler) or not session.in_transaction() or not session.is_active or session.new or session.dirty or session.deleted: raise ValueError("Active clean transaction and handler required")
    inbox_identity(source,event_id); inbox_payload_digest(payload)
    connection=session.connection()
    if connection.dialect.name=="sqlite" and not connection.connection.driver_connection.in_transaction: connection.exec_driver_sql("BEGIN")
    with session.begin_nested():
        return consume(session,source,event_id,payload,lambda s,p:sync_call(handler,s,p))

def inbox_consume_batch(session,events,handler,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000 or not callable(handler): raise ValueError("Invalid batch")
    rows=tuple(islice(events,maximum+1))
    if len(rows)>maximum or not session.in_transaction() or not session.is_active or session.new or session.dirty or session.deleted: raise ValueError("Invalid transaction or batch")
    for source,event_id,payload in rows: inbox_identity(source,event_id); inbox_payload_digest(payload)
    connection=session.connection()
    if connection.dialect.name=="sqlite" and not connection.connection.driver_connection.in_transaction: connection.exec_driver_sql("BEGIN")
    with session.begin_nested(): return tuple(inbox_consume_atomic(session,s,e,p,handler) for s,e,p in rows)

def inbox_consumed(session,source,event_id):
    return session.get(InboxEvent,inbox_identity(source,event_id)) is not None

def inbox_receipt(session,source,event_id):
    row=session.get(InboxEvent,inbox_identity(source,event_id))
    return None if row is None else {"key":row.key,"source":row.source,"digest":row.digest}

def inbox_batch_report(session,events,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid budget")
    rows=tuple(islice(events,maximum+1))
    if len(rows)>maximum: raise ValueError("Event budget exceeded")
    from collections import Counter
    return dict(Counter(inbox_status(session,*row) for row in rows))

def inbox_consume_authorized(session,source,event_id,payload,handler,*,actor,authorize):
    from .orm_tools import sync_call
    inbox_identity(source,event_id); inbox_payload_digest(payload)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,source,event_id) is not True: raise PermissionError("Event denied")
    return inbox_consume_atomic(session,source,event_id,payload,handler)

def inbox_source_registry(handlers):
    if not isinstance(handlers,dict) or not 1<=len(handlers)<=100 or any(not callable(h) for h in handlers.values()):raise ValueError('Invalid handler registry')
    for source in handlers:inbox_identity(source,'check')
    return dict(handlers)

def inbox_routed_inventory(events,handlers,*,maximum=100,max_total=16777216):
    from itertools import islice
    handlers=inbox_source_registry(handlers)
    if type(maximum) is not int or not 1<=maximum<=500 or type(max_total) is not int or not 1<=max_total<=16777216:raise ValueError('Invalid batch limits')
    rows=tuple(islice(events,maximum+1));seen={};total=0;result=[]
    if len(rows)>maximum:raise ValueError('Event budget exceeded')
    for source,event_id,payload in rows:
        if source not in handlers:raise ValueError('Unregistered source')
        key=inbox_identity(source,event_id);fingerprint=inbox_payload_digest(payload)
        raw=json.dumps(payload,sort_keys=True,separators=(',',':'),allow_nan=False).encode();total+=len(raw)
        if total>max_total:raise ValueError('Event byte budget exceeded')
        if key in seen:
            if seen[key]!=fingerprint:raise ValueError('Conflicting event content')
            continue
        seen[key]=fingerprint;result.append((source,event_id,json.loads(raw)))
    return tuple(result)

def inbox_route_authorize(rows,*,actor,authorize):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,source,event_id) is not True for source,event_id,_ in rows):raise PermissionError('Event denied')
    return rows

def inbox_route_preflight(session,rows):
    result=[]
    for source,event_id,payload in rows:result.append({'source':source,'event_id':event_id,'status':inbox_require_consistent(session,source,event_id,payload)})
    return tuple(result)

def inbox_routed_batch(session,events,handlers,*,actor,authorize,maximum=100,max_total=16777216):
    from .orm_tools import sync_call
    handlers=inbox_source_registry(handlers);rows=inbox_routed_inventory(events,handlers,maximum=maximum,max_total=max_total);inbox_route_authorize(rows,actor=actor,authorize=authorize)
    if not session.in_transaction() or not session.is_active or session.new or session.dirty or session.deleted:raise ValueError('Clean transaction required')
    connection=session.connection()
    if connection.dialect.name=='sqlite' and not connection.connection.driver_connection.in_transaction:connection.exec_driver_sql('BEGIN')
    inbox_route_preflight(session,rows);reports=[]
    with session.begin_nested():
        for source,event_id,payload in rows:
            accepted=inbox_consume_atomic(session,source,event_id,payload,lambda s,p:sync_call(handlers[source],s,p));session.flush()
            reports.append({'source':source,'event_id':event_id,'accepted':accepted})
    return tuple(reports)

def inbox_routed_summary(reports):
    result={}
    for row in reports:
        entry=result.setdefault(row['source'],{'accepted':0,'duplicates':0});entry['accepted' if row['accepted'] else 'duplicates']+=1
    return result

def inbox_authorized_receipt(session,source,event_id,*,actor,authorize):
    inbox_identity(source,event_id);inbox_route_authorize([(source,event_id,None)],actor=actor,authorize=authorize)
    return inbox_receipt(session,source,event_id)

def inbox_receipt_batch(session,identities,*,actor,authorize,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=500:raise ValueError('Invalid receipt budget')
    rows=tuple(islice(identities,maximum+1))
    if len(rows)>maximum:raise ValueError('Receipt budget exceeded')
    for source,event_id in rows:inbox_identity(source,event_id)
    inbox_route_authorize([(s,e,None) for s,e in rows],actor=actor,authorize=authorize)
    return tuple(inbox_receipt(session,s,e) for s,e in rows)

def inbox_require_receipts(session,identities,**options):
    receipts=inbox_receipt_batch(session,identities,**options)
    if any(r is None for r in receipts):raise LookupError('Receipt unavailable')
    return receipts

def inbox_verify_receipt(receipt,source,event_id,payload):
    import hmac
    return receipt is not None and receipt['source']==source and hmac.compare_digest(receipt['key'],inbox_identity(source,event_id)) and hmac.compare_digest(receipt['digest'],inbox_payload_digest(payload))
