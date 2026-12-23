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
