"""Transactional async outbox producers with explicit admission budgets."""
from collections import Counter
from copy import deepcopy
from inspect import isawaitable
from math import isfinite
import asyncio
import json
from sqlalchemy.ext.asyncio import AsyncSession
from .database_async_session import async_savepoint_scope, async_transaction
from .event_outbox_dispatch import OutboxEvent, prepare_batch

class AsyncOutboxProducer:
    """Writes join the caller's transaction; savepoints isolate batch failure.

    Events have no network side effects here. A committed outbox row is not
    proof of external delivery. Do not enqueue from a shared AsyncSession
    concurrently or commit the supplied transaction inside policy callbacks.
    """
    def __init__(self,factory,*,maximum_events=100,maximum_bytes=1048576,authorization_timeout=30):
        if not callable(factory):raise TypeError("Session factory required")
        if type(maximum_events) is not int or not 1<=maximum_events<=1000 or type(maximum_bytes) is not int or not 1<=maximum_bytes<=16777216:
            raise ValueError("Invalid event budget")
        if type(authorization_timeout) not in (float,int) or not isfinite(authorization_timeout) or not 0<authorization_timeout<=300:
            raise ValueError("Invalid authorization timeout")
        self.factory=factory;self.maximum_events=maximum_events
        self.maximum_bytes=maximum_bytes;self.authorization_timeout=authorization_timeout

    def prepare(self,entries):
        if not isinstance(entries,(tuple,list)) or not 1<=len(entries)<=self.maximum_events or any(not isinstance(e,(tuple,list)) or len(e)!=2 for e in entries):
            raise ValueError("Invalid event batch")
        return prepare_batch(entries,max_jobs=self.maximum_events,max_total=self.maximum_bytes)

    @staticmethod
    def _report(rows):
        return {"count":len(rows),"bytes":sum(r["bytes"] for r in rows),"events":dict(Counter(r["name"] for r in rows))}

    def preview(self,entries):
        return self._report(self.prepare(entries))

    async def _authorize(self,rows,actor,authorize):
        if actor is None or not callable(authorize):raise PermissionError("Event admission denied")
        timer=asyncio.timeout(self.authorization_timeout)
        async with timer:
            for row in rows:
                allowed=authorize(actor,row["name"],deepcopy(row["payload"]))
                if isawaitable(allowed):allowed=await allowed
                if timer.expired():raise TimeoutError("Event admission expired")
                if allowed is not True:raise PermissionError("Event admission denied")
        if timer.expired():raise TimeoutError("Event admission expired")

    async def preview_authorized(self,entries,*,actor,authorize):
        rows=self.prepare(entries)
        await self._authorize(rows,actor,authorize)
        return self._report(rows)

    @staticmethod
    def _session(session):
        if not isinstance(session,AsyncSession) or not session.in_transaction():
            raise RuntimeError("Active async transaction required")
        return session.get_transaction()

    async def _write(self,session,rows):
        self._session(session)
        # Use the same serialized representation as prepare_event's budget.
        models=[OutboxEvent(name=r["name"],payload=json.dumps(r["payload"],allow_nan=False),delivered=0) for r in rows]
        async with async_savepoint_scope(session):
            session.add_all(models)
            await session.flush()
            return tuple(row.id for row in models)

    async def enqueue(self,session,name,payload):
        return (await self.enqueue_many(session,[(name,payload)]))[0]

    async def enqueue_many(self,session,entries):
        self._session(session)
        return await self._write(session,self.prepare(entries))

    async def enqueue_authorized(self,session,entries,*,actor,authorize):
        transaction=self._session(session)
        rows=self.prepare(entries)
        await self._authorize(rows,actor,authorize)
        if not transaction.is_active or session.get_transaction() is not transaction:
            raise RuntimeError("Transaction changed during admission")
        return await self._write(session,rows)

    async def enqueue_report(self,session,entries):
        self._session(session)
        rows=self.prepare(entries)
        ids=await self._write(session,rows)
        return {**self._report(rows),"ids":ids}

    async def run(self,entries):
        rows=self.prepare(entries)
        async with async_transaction(self.factory) as session:
            return await self._write(session,rows)

    async def run_authorized(self,entries,*,actor,authorize):
        rows=self.prepare(entries)
        await self._authorize(rows,actor,authorize)
        async with async_transaction(self.factory) as session:
            return await self._write(session,rows)

    async def run_report(self,entries,*,actor,authorize):
        rows=self.prepare(entries)
        await self._authorize(rows,actor,authorize)
        async with async_transaction(self.factory) as session:
            ids=await self._write(session,rows)
        return {**self._report(rows),"ids":ids}
