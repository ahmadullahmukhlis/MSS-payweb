"""Durable ordered consumer checkpoints with atomic local database effects.

Install the table in an application migration. Only trusted handlers may use
the supplied connection; they must not commit, roll back or perform external
side effects. Supports SQLite and PostgreSQL, not a distributed event broker.
"""
from dataclasses import dataclass
from sqlalchemy import Table,Column,String,BigInteger,select,update
from sqlalchemy.engine import Engine
from .event_transactional_inbox import _identity
from .event_consumer_checkpoint import ConsumerCheckpoint
from .orm_tools import sync_call


def checkpoint_table(metadata,*,name="pyweb_consumer_offsets"):
    import re
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,62}",name):
        raise ValueError("Invalid checkpoint table name")
    return Table(name,metadata,Column("consumer",String(128),primary_key=True),
                 Column("offset",BigInteger,nullable=False))


class CheckpointGap(ValueError):
    pass


@dataclass(frozen=True)
class OffsetReceipt:
    consumer:str
    offset:int
    processed:bool


class TransactionalCheckpoints:
    def __init__(self,engine,table,*,max_payload_bytes=1048576):
        if not isinstance(engine,Engine) or engine.dialect.name not in ("sqlite","postgresql"):
            raise ValueError("Expected SQLite or PostgreSQL engine")
        if (not isinstance(table,Table) or set(table.c.keys())!={"consumer","offset"}
                or set(table.primary_key.columns.keys())!={"consumer"}):
            raise ValueError("Invalid checkpoint table")
        if type(max_payload_bytes) is not int or not 1<=max_payload_bytes<=16777216:
            raise ValueError("Invalid payload budget")
        self.engine,self.table=engine,table
        self.max_payload_bytes=max_payload_bytes

    def current(self,consumer):
        consumer=_identity(consumer,128)
        with self.engine.connect() as connection:
            offset=connection.scalar(select(self.table.c.offset).where(self.table.c.consumer==consumer))
        return ConsumerCheckpoint(consumer,0 if offset is None else offset)

    def consume(self,consumer,offset,payload,handler):
        consumer=_identity(consumer,128)
        if type(offset) is not int or not 1<=offset<2**63:
            raise ValueError("Invalid event offset")
        if type(payload) is not bytes or len(payload)>self.max_payload_bytes or not callable(handler):
            raise ValueError("Invalid event input")
        if self.engine.dialect.name=="sqlite":
            from sqlalchemy.dialects.sqlite import insert
        else:
            from sqlalchemy.dialects.postgresql import insert
        table=self.table
        with self.engine.begin() as connection:
            # Establish a durable row and acquire the write lock before effects.
            connection.execute(insert(table).values(consumer=consumer,offset=0)
                .on_conflict_do_nothing(index_elements=[table.c.consumer])).close()
            result=connection.execute(update(table).where(table.c.consumer==consumer,
                table.c.offset==offset-1).values(offset=offset).returning(table.c.offset))
            try:advanced=result.scalar_one_or_none()
            finally:result.close()
            if advanced is None:
                previous=connection.scalar(select(table.c.offset).where(table.c.consumer==consumer))
                if previous is not None and previous>=offset:
                    return OffsetReceipt(consumer,offset,False)
                raise CheckpointGap("Event offset gap")
            sync_call(handler,connection,payload)
            return OffsetReceipt(consumer,offset,True)


    def consume_many(self,consumer,events,handler,*,maximum=100,max_total_bytes=16777216):
        """Apply one contiguous batch of local effects in a single transaction.

        Replayed prefixes are ignored, as with consume(). An unexpected gap
        or failing handler rolls back every newly applied effect in the batch.
        """
        from itertools import islice
        consumer=_identity(consumer,128)
        if (type(maximum) is not int or not 1<=maximum<=1000
                or type(max_total_bytes) is not int or not 1<=max_total_bytes<=67108864
                or not callable(handler)):
            raise ValueError("Invalid batch policy")
        rows=tuple(islice(events,maximum+1))
        if not 1<=len(rows)<=maximum:
            raise ValueError("Invalid event count")
        total=0;previous=None
        for row in rows:
            if not isinstance(row,(tuple,list)) or len(row)!=2:
                raise ValueError("Invalid event")
            offset,payload=row
            if type(offset) is not int or not 1<=offset<2**63:
                raise ValueError("Invalid event offset")
            if previous is not None and offset!=previous+1:
                raise CheckpointGap("Noncontiguous batch")
            if type(payload) is not bytes or len(payload)>self.max_payload_bytes:
                raise ValueError("Invalid event payload")
            total+=len(payload)
            if total>max_total_bytes:raise ValueError("Batch payload budget exceeded")
            previous=offset
        rows=tuple((offset,payload) for offset,payload in rows)
        if self.engine.dialect.name=="sqlite":
            from sqlalchemy.dialects.sqlite import insert
        else:
            from sqlalchemy.dialects.postgresql import insert
        table=self.table
        with self.engine.begin() as connection:
            connection.execute(insert(table).values(consumer=consumer,offset=0)
                .on_conflict_do_nothing(index_elements=[table.c.consumer])).close()
            # Acquire the row's write lock on both supported databases.
            with connection.execute(update(table).where(table.c.consumer==consumer)
                    .values(offset=table.c.offset).returning(table.c.offset)) as result:
                current=result.scalar_one()
            pending=tuple((offset,payload) for offset,payload in rows if offset>current)
            if pending and pending[0][0]!=current+1:
                raise CheckpointGap("Event offset gap")
            if pending:
                for offset,payload in pending:
                    sync_call(handler,connection,payload)
                result=connection.execute(update(table).where(table.c.consumer==consumer,
                    table.c.offset==current).values(offset=pending[-1][0]))
                try:
                    if result.rowcount!=1:raise RuntimeError("Checkpoint changed")
                finally:result.close()
            return tuple(OffsetReceipt(consumer,offset,offset>current) for offset,_ in rows)

    def current_many(self,consumers):
        """Return a bounded consumer inventory from a single database read."""
        if not isinstance(consumers,(tuple,list)) or not 1<=len(consumers)<=500:
            raise ValueError("Invalid consumer inventory")
        names=tuple(_identity(name,128) for name in consumers)
        if len(set(names))!=len(names):raise ValueError("Duplicate consumers")
        with self.engine.connect() as connection:
            with connection.execute(select(self.table.c.consumer,self.table.c.offset)
                    .where(self.table.c.consumer.in_(names))) as result:
                rows={name:offset for name,offset in result}
        return {name:ConsumerCheckpoint(name,rows.get(name,0)) for name in names}
