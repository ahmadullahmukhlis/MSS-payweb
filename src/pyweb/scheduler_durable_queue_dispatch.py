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

    def dispatch(self, name, instant, handler, payload=None):
        key = self._key(name, instant)
        if not isinstance(handler,str) or handler not in self.queue.handlers:
            raise ValueError("Unknown scheduled job")
        try:
            raw = json.dumps([handler,payload], ensure_ascii=False, allow_nan=False,
                             sort_keys=True, separators=(",",":")).encode("utf-8")
        except (TypeError, ValueError, RecursionError):
            raise ValueError("Invalid scheduled payload") from None
        if len(raw) > self.max_payload_bytes:
            raise ValueError("Scheduled payload exceeds budget")
        fingerprint = sha256(raw).hexdigest()
        _, snapshot = json.loads(raw)
        with self.queue.db.transaction() as session:
            table = ScheduledDispatch.__table__
            dialect = session.get_bind(mapper=ScheduledDispatch).dialect.name
            if dialect == "sqlite":
                from sqlalchemy.dialects.sqlite import insert
            elif dialect == "postgresql":
                from sqlalchemy.dialects.postgresql import insert
            else:
                raise ValueError("Unsupported schedule dispatch dialect")
            statement = insert(table).values(
                run_key=key, name=name, namespace=self.namespace,
                instant=instant.astimezone(timezone.utc).isoformat(), fingerprint=fingerprint,
            ).on_conflict_do_nothing(index_elements=[table.c.run_key]).returning(table.c.run_key)
            with session.execute(statement) as result:
                inserted = result.scalar_one_or_none()
            if inserted is None:
                row = session.execute(select(table.c.job_id,table.c.fingerprint)
                                      .where(table.c.run_key==key)).one()
                if not compare_digest(row.fingerprint,fingerprint):
                    raise ScheduleConflict("Scheduled occurrence has different job data")
                if row.job_id is None:
                    raise RuntimeError("Incomplete scheduled receipt")
                return DispatchReceipt(key,row.job_id,False)
            job_id = self.queue.dispatch_at(handler,instant,snapshot,session=session)
            session.execute(update(table).where(table.c.run_key==key).values(job_id=job_id))
            return DispatchReceipt(key,job_id,True)

    def receipt(self, name, instant):
        key = self._key(name,instant)
        with self.queue.db.transaction() as session:
            row = session.get(ScheduledDispatch,key)
            return None if row is None else DispatchReceipt(key,row.job_id,False)
