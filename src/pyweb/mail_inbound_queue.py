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
from sqlalchemy import String, LargeBinary, Integer, select, update, func, exists, literal, case
from sqlalchemy.orm import Mapped,mapped_column

from .database import Model
from .queue import Queue, Job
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
            if not raw:raise LookupError("Inbound MIME retired")
            if len(raw)>self.max_bytes or not compare_digest(sha256(raw).hexdigest(),row.digest):
                raise ValueError("Invalid stored MIME")
            return raw

    @staticmethod
    def _scope(source,actor,authorize,action):
        if not isinstance(source,str) or not _ID.fullmatch(source):raise ValueError("Invalid source")
        if actor is None or not callable(authorize) or sync_call(authorize,actor,source,action) is not True:
            raise PermissionError("Inbox access denied")

    def inventory(self,source,*,actor,authorize,after=None,limit=100):
        """Metadata only, scoped by provider; never includes raw MIME."""
        self._scope(source,actor,authorize,"inventory")
        if type(limit) is not int or not 1<=limit<=500 or after is not None and (not isinstance(after,str) or not re.fullmatch(r"[a-f0-9]{64}",after)):
            raise ValueError("Invalid inbox page")
        t=InboundMailRecord
        conditions=[t.source==source]
        if after is not None:conditions.append(t.identity>after)
        with self.queue.db.transaction() as session:
            rows=session.execute(select(t.identity,t.received,t.job_id,func.length(t.raw)).where(*conditions).order_by(t.identity).limit(limit+1)).all()
        return {"items":[{"identity":i,"received":stamp,"job_id":job,"bytes":size,"retired":size==0} for i,stamp,job,size in rows[:limit]],
                "next_after":rows[limit-1][0] if len(rows)>limit else None}

    def retire_completed(self,source,*,before,actor,authorize,limit=100,dry_run=False):
        """Erase MIME only for old, completed deliveries; preserve dedup receipts.

        Use before as a retention cutoff. Failed, running, missing and
        cancelled jobs are deliberately excluded. Backups require their own
        retention policy; this is logical deletion, not secure media erasure.
        """
        self._scope(source,actor,authorize,"retire")
        if not isinstance(before,datetime) or before.utcoffset() is None or type(limit) is not int or not 1<=limit<=500 or type(dry_run) is not bool:
            raise ValueError("Invalid retirement policy")
        cutoff=before.astimezone(timezone.utc).isoformat(timespec="microseconds")
        # Stored UTC ISO timestamps may omit microseconds. At a whole-second
        # boundary treat the shorter representation as the same instant.
        if before.microsecond==0:cutoff=before.astimezone(timezone.utc).isoformat(timespec="seconds")
        t=InboundMailRecord
        done=self._matching_job(t,"done")
        conditions=(t.source==source,t.received<cutoff,func.length(t.raw)>0,done)
        with self.queue.db.transaction() as session:
            ids=tuple(session.scalars(select(t.identity).where(*conditions).order_by(t.identity).limit(limit)))
            if dry_run or not ids:return {"selected":len(ids),"retired":0}
            result=session.execute(update(t).where(t.identity.in_(ids),*conditions).values(raw=b""))
            return {"selected":len(ids),"retired":result.rowcount}

    def _matching_job(self,t,state=None):
        # Queue.dispatch uses default JSON separators and ensure_ascii=False.
        # Identity is a lowercase hex digest. Match the exact canonical payload
        # as well as the numeric ID: SQLite may reuse purged job IDs.
        payload=literal('{"inbound_mail_id": "')+t.identity+literal('"}')
        conditions=[Job.id==t.job_id,Job.name==self.handler,Job.payload==payload]
        if state is not None:conditions.append(Job.state==state)
        return exists(select(Job.id).where(*conditions))

    def delivery_status(self,source,*,actor,authorize,after=None,limit=100):
        """Provider-scoped metadata with verified job linkage; no MIME or payload."""
        self._scope(source,actor,authorize,"inventory")
        if type(limit) is not int or not 1<=limit<=500 or after is not None and (not isinstance(after,str) or not re.fullmatch(r"[a-f0-9]{64}",after)):
            raise ValueError("Invalid inbox page")
        t=InboundMailRecord
        payload=literal('{"inbound_mail_id": "')+t.identity+literal('"}')
        job_state=select(Job.state).where(Job.id==t.job_id,Job.name==self.handler,Job.payload==payload).correlate(t).scalar_subquery()
        conditions=[t.source==source]
        if after is not None:conditions.append(t.identity>after)
        with self.queue.db.transaction() as session:
            rows=session.execute(select(t.identity,t.received,func.length(t.raw),job_state).where(*conditions).order_by(t.identity).limit(limit+1)).all()
        return {"items":[{"identity":i,"received":stamp,"bytes":size,"retired":size==0,
                          "state":state or "unlinked"} for i,stamp,size,state in rows[:limit]],
                "next_after":rows[limit-1][0] if len(rows)>limit else None}

    def delivery_summary(self,source,*,actor,authorize):
        self._scope(source,actor,authorize,"inventory")
        t=InboundMailRecord
        payload=literal('{"inbound_mail_id": "')+t.identity+literal('"}')
        state=func.coalesce(Job.state,"unlinked").label("state")
        stmt=select(state,func.count(),func.coalesce(func.sum(func.length(t.raw)),0),
                    func.sum(case((func.length(t.raw)==0,1),else_=0))).select_from(t).outerjoin(
                    Job,(Job.id==t.job_id)&(Job.name==self.handler)&(Job.payload==payload)
                    ).where(t.source==source).group_by(state)
        with self.queue.db.transaction() as session:rows=session.execute(stmt).all()
        return {"total":sum(n for _,n,_,_ in rows),"bytes":sum(size for _,_,size,_ in rows),
                "retired":sum(n for _,_,_,n in rows),"states":{state:n for state,n,_,_ in rows}}

    def retire_reviewed(self,source,identities,*,before,actor,authorize,dry_run=False):
        """Retire only explicitly reviewed identities that still meet policy."""
        self._scope(source,actor,authorize,"retire")
        if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=500 or any(not isinstance(i,str) or not re.fullmatch(r"[a-f0-9]{64}",i) for i in identities) or len(set(identities))!=len(identities):
            raise ValueError("Invalid reviewed inventory")
        if not isinstance(before,datetime) or before.utcoffset() is None or type(dry_run) is not bool:
            raise ValueError("Invalid retirement policy")
        cutoff=before.astimezone(timezone.utc).isoformat(timespec="microseconds" if before.microsecond else "seconds")
        t=InboundMailRecord
        conditions=(t.source==source,t.identity.in_(tuple(identities)),t.received<cutoff,
                    func.length(t.raw)>0,self._matching_job(t,"done"))
        with self.queue.db.transaction() as session:
            if dry_run:
                selected=session.scalar(select(func.count()).select_from(t).where(*conditions))
                return {"requested":len(identities),"selected":selected,"retired":0}
            result=session.execute(update(t).where(*conditions).values(raw=b""))
            return {"requested":len(identities),"selected":result.rowcount,"retired":result.rowcount}
