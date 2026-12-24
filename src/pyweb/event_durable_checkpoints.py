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
