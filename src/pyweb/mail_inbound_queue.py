"""Persist incoming MIME and enqueue its identifier atomically.

Provider authentication must be verified before admission. MIME sender headers
are not authentication. Consumers must be idempotent; stored MIME is private
application data and requires an explicit retention policy.
"""
from dataclasses import dataclass
from datetime import datetime,timezone
from hashlib import sha256
from hmac import compare_digest
import json
import re
from sqlalchemy import String, LargeBinary, Integer, select, update
from sqlalchemy.orm import Mapped,mapped_column

from .database import Model
from .queue import Queue
from .orm_tools import sync_call
from .mail_inbound_mime import mime_message,mime_parts

_ID=re.compile(r"[A-Za-z0-9_.:@+-]{1,200}")


class InboundMailRecord(Model):
    __tablename__="pyweb_inbound_mail"
    identity:Mapped[str]=mapped_column(String(64),primary_key=True)
    source:Mapped[str]=mapped_column(String(200),nullable=False)
    digest:Mapped[str]=mapped_column(String(64),nullable=False)
    received:Mapped[str]=mapped_column(String(64),nullable=False)
    raw:Mapped[bytes]=mapped_column(LargeBinary,nullable=False)
    job_id:Mapped[int|None]=mapped_column(Integer,nullable=True)


@dataclass(frozen=True)
class MailReceipt:
    identity:str
    job_id:int
    created:bool


class InboundMailQueue:
    def __init__(self,queue,handler,*,max_bytes=1048576,max_parts=100):
        if not isinstance(queue,Queue) or not queue.registered(handler):
            raise ValueError("Registered queue handler required")
        if (type(max_bytes) is not int or not 1<=max_bytes<=16777216
                or type(max_parts) is not int or not 1<=max_parts<=1000):
            raise ValueError("Invalid inbound mail budget")
        self.queue,self.handler=queue,handler
        self.max_bytes,self.max_parts=max_bytes,max_parts

    def accept(self,source,delivery_id,raw,*,actor,authorize):
        if any(not isinstance(v,str) or not _ID.fullmatch(v) for v in (source,delivery_id)):
            raise ValueError("Invalid delivery identity")
        if actor is None or not callable(authorize) or sync_call(authorize,actor,source,delivery_id) is not True:
            raise PermissionError("Inbound delivery denied")
        if type(raw) is not bytes or not 1<=len(raw)<=self.max_bytes:
            raise ValueError("Invalid MIME size")
        parts=mime_parts(mime_message(raw,maximum=self.max_bytes),maximum=self.max_parts)
        if any(part.defects for part in parts):
            raise ValueError("Malformed MIME")
        identity=sha256(json.dumps([source,delivery_id],separators=(",",":")).encode()).hexdigest()
        digest=sha256(raw).hexdigest()
        table=InboundMailRecord.__table__
        with self.queue.db.transaction() as session:
            dialect=session.get_bind(mapper=InboundMailRecord).dialect.name
            if dialect=="sqlite":
                from sqlalchemy.dialects.sqlite import insert
            elif dialect=="postgresql":
                from sqlalchemy.dialects.postgresql import insert
            else:
                raise ValueError("Unsupported inbound mail database")
            stmt=insert(table).values(identity=identity,source=source,digest=digest,
                  raw=raw,received=datetime.now(timezone.utc).isoformat()
                  ).on_conflict_do_nothing(index_elements=[table.c.identity]).returning(table.c.identity)
            created=session.execute(stmt).scalar_one_or_none() is not None
            if not created:
                old=session.execute(select(table.c.digest,table.c.job_id).where(table.c.identity==identity)).one()
                if not compare_digest(old.digest,digest):
                    raise ValueError("Delivery identity conflict")
                if old.job_id is None:
                    raise RuntimeError("Incomplete delivery receipt")
                return MailReceipt(identity,old.job_id,False)
            job_id=self.queue.dispatch(self.handler,{"inbound_mail_id":identity},session=session)
            session.execute(update(table).where(table.c.identity==identity).values(job_id=job_id))
            return MailReceipt(identity,job_id,True)

    def read(self,identity,*,actor,authorize):
        if not isinstance(identity,str) or not re.fullmatch(r"[a-f0-9]{64}",identity):
            raise ValueError("Invalid inbox identity")
        if actor is None or not callable(authorize) or sync_call(authorize,actor,identity) is not True:
            raise PermissionError("Inbox access denied")
        with self.queue.db.transaction() as session:
            row=session.get(InboundMailRecord,identity)
            if row is None:
                raise LookupError("Inbound mail unavailable")
            raw=bytes(row.raw)
            if len(raw)>self.max_bytes or not compare_digest(sha256(raw).hexdigest(),row.digest):
                raise ValueError("Invalid stored MIME")
            return raw
