"""Async transactional consumption of database-only event handlers."""
from contextlib import asynccontextmanager
from inspect import isawaitable
from types import MappingProxyType
from sqlalchemy import select,update,func
from .event_outbox_dispatch import OutboxEvent,outbox_consumer_registry
from .http_json_body_strict import decode_strict_json
from .database_async_session import async_transaction

@asynccontextmanager
async def _savepoint(session):
    # SQLite legacy transaction mode does not begin on SELECT or SAVEPOINT.
    connection=await session.connection()
    if connection.dialect.name=="sqlite":
        def ensure_outer(conn):
            if not conn.connection.driver_connection.in_transaction:
                conn.exec_driver_sql("BEGIN")
        await connection.run_sync(ensure_outer)
    async with session.begin_nested():yield

class AsyncOutboxConsumer:
    """Handlers must perform all effects using the supplied AsyncSession.

    PostgreSQL and SQLite with UPDATE RETURNING are supported. Do not use
    this consumer for network side effects or mix it with legacy drain().
    """
    def __init__(self,factory,handlers):
        if not callable(factory):raise TypeError("Session factory required")
        self.factory=factory
        self.handlers=MappingProxyType(outbox_consumer_registry(handlers))

    def names(self):return tuple(self.handlers)

    def _selection(self,names):
        if names is None:return self.names()
        if not isinstance(names,(tuple,list)) or not 1<=len(names)<=1000 or any(not isinstance(n,str) or n not in self.handlers for n in names) or len(set(names))!=len(names):
            raise ValueError("Invalid handler selection")
        return tuple(names)

    @staticmethod
    def _limit(limit):
        if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid batch limit")
        return limit

    @staticmethod
    def _session(session):
        if not session.in_transaction():raise RuntimeError("Transaction required")
        if session.get_bind().dialect.name not in ("sqlite","postgresql"):
            raise ValueError("Unsupported outbox dialect")

    async def inventory(self,session,*,names=None,after=0,limit=100):
        self._session(session)
        names=self._selection(names);self._limit(limit)
        if type(after) is not int or not 0<=after<2**63:raise ValueError("Invalid continuation")
        t=OutboxEvent
        result=await session.execute(select(t.id,t.name).where(t.delivered==0,t.name.in_(names),t.id>after).order_by(t.id).limit(limit+1))
        rows=result.all()
        return {"items":tuple({"id":i,"name":n} for i,n in rows[:limit]),
                "next_after":rows[limit-1][0] if len(rows)>limit else None}

    async def consume_one(self,session,identity,name):
        self._session(session)
        self._selection([name])
        if type(identity) is not int or not 1<=identity<2**63:raise ValueError("Invalid identity")
        t=OutboxEvent
        async with _savepoint(session):
            result=await session.execute(update(t).where(t.id==identity,t.name==name,t.delivered==0).values(delivered=1).returning(t.payload))
            raw=result.scalar_one_or_none()
            if raw is None:return False
            payload=decode_strict_json(raw.encode("utf-8"),max_bytes=65536)
            transaction=session.get_transaction()
            nested=session.get_nested_transaction()
            pending=self.handlers[name](session,identity,payload)
            if not isawaitable(pending):raise TypeError("Async handler required")
            await pending
            if not transaction.is_active or session.get_transaction() is not transaction or not nested.is_active or session.get_nested_transaction() is not nested:
                raise RuntimeError("Handler ended its transaction")
            await session.flush()
            return True

    async def consume(self,session,*,names=None,limit=100):
        names=self._selection(names);self._limit(limit)
        self._session(session)
        async with _savepoint(session):
            page=await self.inventory(session,names=names,limit=limit)
            done=[]
            for row in page["items"]:
                if await self.consume_one(session,row["id"],row["name"]):done.append(row["id"])
            return tuple(done)

    async def run(self,*,names=None,limit=100):
        names=self._selection(names);self._limit(limit)
        async with async_transaction(self.factory) as session:
            return await self.consume(session,names=names,limit=limit)

    async def backlog(self,*,names=None):
        names=self._selection(names);t=OutboxEvent
        async with async_transaction(self.factory) as session:
            self._session(session)
            result=await session.execute(select(t.name,func.count()).where(t.delivered==0,t.name.in_(names)).group_by(t.name))
            counts=dict(result.all())
            return {name:counts.get(name,0) for name in names}

    async def run_authorized(self,*,actor,authorize,names=None,limit=100):
        names=self._selection(names);self._limit(limit)
        if actor is None or not callable(authorize):raise PermissionError("Consumption denied")
        for name in names:
            allowed=authorize(actor,name)
            if isawaitable(allowed):allowed=await allowed
            if allowed is not True:raise PermissionError("Consumption denied")
        return await self.run(names=names,limit=limit)

    async def require_empty(self,*,names=None):
        counts=await self.backlog(names=names)
        if any(counts.values()):raise RuntimeError("Outbox backlog remains")
        return counts
