"""Deduplicate event handling and database writes in the same transaction."""
from dataclasses import dataclass
from hashlib import sha256
from datetime import datetime, timezone
from hmac import compare_digest
import re

from sqlalchemy import Table, Column, String, DateTime, select
from sqlalchemy.engine import Engine
from .orm_tools import sync_call

_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,62}")


def inbox_table(metadata, *, name="pyweb_event_inbox"):
    """Return a migration-owned table; does not create a database schema."""
    if not isinstance(name, str) or not _NAME.fullmatch(name):
        raise ValueError("Invalid inbox table name")
    return Table(name, metadata,
                 Column("consumer", String(128), primary_key=True),
                 Column("event_id", String(256), primary_key=True),
                 Column("payload_sha256", String(64), nullable=False),
                 Column("processed_at", DateTime(timezone=True), nullable=False))


def _identity(value, maximum):
    if (not isinstance(value, str) or not 1 <= len(value) <= maximum
            or not value.isascii() or any(ord(c) < 33 or ord(c) > 126 for c in value)):
        raise ValueError("Invalid event identity")
    return value


class EventIdentityConflict(ValueError):
    """An event ID was reused with different bytes."""


@dataclass(frozen=True)
class InboxResult:
    consumer: str
    event_id: str
    processed: bool


class TransactionalInbox:
    """Handlers must use the supplied connection, without committing it.

    This guarantees deduplication of committed local database effects, not
    exactly-once delivery of external HTTP, mail or other side effects.
    """

    def __init__(self, engine, table, *, max_payload_bytes=1048576):
        if not isinstance(engine, Engine) or engine.dialect.name not in ("sqlite", "postgresql"):
            raise ValueError("Expected SQLite or PostgreSQL engine")
        if (not isinstance(table, Table) or
                set(table.c.keys()) != {"consumer", "event_id", "payload_sha256", "processed_at"}
                or set(table.primary_key.columns.keys()) != {"consumer", "event_id"}):
            raise ValueError("Invalid inbox table")
        if type(max_payload_bytes) is not int or not 1 <= max_payload_bytes <= 16777216:
            raise ValueError("Invalid payload budget")
        self.engine, self.table = engine, table
        self.max_payload_bytes = max_payload_bytes

    def _condition(self, consumer, event_id):
        return (self.table.c.consumer == _identity(consumer, 128),
                self.table.c.event_id == _identity(event_id, 256))

    def contains(self, consumer, event_id):
        condition = self._condition(consumer, event_id)
        with self.engine.connect() as connection:
            return connection.scalar(select(self.table.c.event_id).where(*condition)) is not None

    def consume(self, consumer, event_id, payload, handler):
        condition = self._condition(consumer, event_id)
        if type(payload) is not bytes or len(payload) > self.max_payload_bytes:
            raise ValueError("Invalid event payload")
        if not callable(handler):
            raise TypeError("Expected event handler")
        digest = sha256(payload).hexdigest()
        if self.engine.dialect.name == "sqlite":
            from sqlalchemy.dialects.sqlite import insert
        else:
            from sqlalchemy.dialects.postgresql import insert
        statement = insert(self.table).values(
            consumer=consumer, event_id=event_id, payload_sha256=digest,
            processed_at=datetime.now(timezone.utc),
        ).on_conflict_do_nothing(
            index_elements=[self.table.c.consumer, self.table.c.event_id]
        ).returning(self.table.c.event_id)
        with self.engine.begin() as connection:
            with connection.execute(statement) as result:
                inserted = result.scalar_one_or_none()
            if inserted is None:
                previous = connection.scalar(
                    select(self.table.c.payload_sha256).where(*condition)
                )
                if previous is None or not compare_digest(previous, digest):
                    raise EventIdentityConflict("Event identity conflict")
                return InboxResult(consumer, event_id, False)
            sync_call(handler, connection, payload)
            return InboxResult(consumer, event_id, True)
