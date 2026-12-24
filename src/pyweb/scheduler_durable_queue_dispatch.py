"""Persist each scheduled occurrence and its queue dispatch in one transaction."""
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from hmac import compare_digest
import json

from sqlalchemy import String, Integer, select, update
from sqlalchemy.orm import Mapped, mapped_column
from .database import Model
from .queue import Queue
from .scheduler_run_key import scheduled_run_key
from .cache_json_codec import canonical_cache_bytes
from .orm_tools import sync_call
from itertools import islice


class ScheduledDispatch(Model):
    __tablename__ = "pyweb_scheduled_dispatches"
    run_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    namespace: Mapped[str] = mapped_column(String(256), nullable=False)
    instant: Mapped[str] = mapped_column(String(64), nullable=False)
    fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    job_id: Mapped[int | None] = mapped_column(Integer, nullable=True)


@dataclass(frozen=True)
class DispatchReceipt:
    run_key: str
    job_id: int
    created: bool


class ScheduleConflict(ValueError):
    pass


class DurableScheduleQueue:
    """Deduplicate enqueueing, not execution. Queue handlers must be idempotent."""

    def __init__(self, queue, *, namespace="default", max_payload_bytes=65536):
        if not isinstance(queue, Queue):
            raise TypeError("Expected framework Queue")
        if (not isinstance(namespace,str) or not 1 <= len(namespace) <= 256
                or any(ord(c) < 33 or ord(c) == 127 for c in namespace)):
            raise ValueError("Invalid schedule namespace")
        if type(max_payload_bytes) is not int or not 1 <= max_payload_bytes <= 1048576:
            raise ValueError("Invalid payload budget")
        self.queue, self.namespace, self.max_payload_bytes = queue, namespace, max_payload_bytes

    def _key(self, name, instant):
        if (not isinstance(name,str) or not 1 <= len(name) <= 256
                or any(ord(c) < 33 or ord(c) == 127 for c in name)
                or not isinstance(instant,datetime) or instant.utcoffset() is None):
            raise ValueError("Invalid schedule occurrence")
        return scheduled_run_key(name, instant, namespace=self.namespace)

    def _prepare(self,name,instant,handler,payload):
        key=self._key(name,instant)
        if not isinstance(handler,str) or handler not in self.queue.handlers:
            raise ValueError("Unknown scheduled job")
        try:
            raw=canonical_cache_bytes([handler,payload],maximum=self.max_payload_bytes)
        except (TypeError,ValueError,RecursionError,UnicodeError):
            raise ValueError("Invalid scheduled payload") from None
        return (key,name,instant.astimezone(timezone.utc),handler,raw)

    def _dispatch(self,session,namespace,plan):
        key,name,instant,handler,raw=plan
        fingerprint=sha256(raw).hexdigest()
        _,snapshot=json.loads(raw)
        table=ScheduledDispatch.__table__
        dialect=session.get_bind(mapper=ScheduledDispatch).dialect.name
        if dialect=="sqlite":
            from sqlalchemy.dialects.sqlite import insert
        elif dialect=="postgresql":
            from sqlalchemy.dialects.postgresql import insert
        else:
            raise ValueError("Unsupported schedule dispatch dialect")
        statement=insert(table).values(run_key=key,name=name,namespace=namespace,
            instant=instant.isoformat(),fingerprint=fingerprint).on_conflict_do_nothing(
                index_elements=[table.c.run_key]).returning(table.c.run_key)
        inserted=session.execute(statement).scalar_one_or_none()
        if inserted is None:
            row=session.execute(select(table.c.job_id,table.c.fingerprint)
                                .where(table.c.run_key==key)).one()
            if not compare_digest(row.fingerprint,fingerprint):
                raise ScheduleConflict("Scheduled occurrence has different job data")
            if row.job_id is None:raise RuntimeError("Incomplete scheduled receipt")
            return DispatchReceipt(key,row.job_id,False)
        job_id=self.queue.dispatch_at(handler,instant,snapshot,session=session)
        session.execute(update(table).where(table.c.run_key==key).values(job_id=job_id))
        return DispatchReceipt(key,job_id,True)

    def dispatch(self,name,instant,handler,payload=None):
        plan=self._prepare(name,instant,handler,payload)
        with self.queue.db.transaction() as session:
            return self._dispatch(session,self.namespace,plan)

    def dispatch_many(self,entries,*,actor,authorize,maximum=100,max_total_bytes=1048576):
        """Atomically admit and enqueue distinct occurrences, or roll back all.

        Deduplication covers the queue write only. Retain receipts for the replay
        horizon and use idempotent job handlers for execution retries.
        """
        if type(maximum) is not int or not 1<=maximum<=100:
            raise ValueError("Invalid schedule batch count")
        if type(max_total_bytes) is not int or not 1<=max_total_bytes<=16777216:
            raise ValueError("Invalid schedule batch byte budget")
        if actor is None or not callable(authorize):
            raise PermissionError("Schedule policy required")
        namespace=self.namespace
        queue=self.queue
        plans=[];keys=set();total=0
        for entry in islice(entries,maximum+1):
            if len(plans)==maximum or not isinstance(entry,(tuple,list)) or len(entry)!=4:
                raise ValueError("Invalid schedule batch")
            plan=self._prepare(*entry)
            if plan[0] in keys:raise ValueError("Duplicate scheduled occurrence")
            keys.add(plan[0]);total+=len(plan[-1])
            if total>max_total_bytes:raise ValueError("Schedule batch exceeds byte budget")
            plans.append(plan)
        for key,name,instant,handler,raw in plans:
            if sync_call(authorize,actor,namespace,name,instant,handler,json.loads(raw)[1]) is not True:
                raise PermissionError("Schedule occurrence denied")
        if self.queue is not queue or self.namespace!=namespace:
            raise RuntimeError("Schedule configuration changed")
        if not plans:return ()
        # Stable lock acquisition order for overlapping batches.
        with queue.db.transaction() as session:
            results={plan[0]:self._dispatch(session,namespace,plan) for plan in sorted(plans,key=lambda row:row[0])}
        return tuple(results[plan[0]] for plan in plans)

    def receipt(self, name, instant):
        key = self._key(name,instant)
        with self.queue.db.transaction() as session:
            row = session.get(ScheduledDispatch,key)
            return None if row is None else DispatchReceipt(key,row.job_id,False)
