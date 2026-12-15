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
