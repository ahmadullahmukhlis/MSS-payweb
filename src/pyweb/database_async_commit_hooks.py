"""Commit callbacks for owned asynchronous database transactions.

Callbacks are in-process, not durable. A callback failure cannot undo a
committed transaction. Use an outbox for crash-safe external delivery.
"""
from contextlib import asynccontextmanager
from functools import partial
from inspect import isawaitable
from itertools import islice
import asyncio

from .database_async_session import async_transaction, async_call, async_savepoint_scope


class AsyncCommitHooks:
    def __init__(self,session,*,maximum=100):
        if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid callback budget")
        if not session.in_transaction():raise RuntimeError("Transaction required")
        self.session=session
        self.maximum=maximum
        self._callbacks={}
        self._state="open"
        self._owner=asyncio.current_task()

    def _check(self):
        if asyncio.current_task() is not self._owner:raise RuntimeError("Transaction hooks belong to another task")
        if self._state!="open":raise RuntimeError("Registration closed")
        if not self.session.in_transaction():raise RuntimeError("Transaction required")

    def register_many(self,entries):
        self._check()
        rows=tuple(islice(entries,self.maximum+1))
        if len(rows)+len(self._callbacks)>self.maximum:raise ValueError("Callback budget exceeded")
        if any(not isinstance(row,(tuple,list)) or len(row)!=2 or not isinstance(row[0],str)
               or not 1<=len(row[0])<=128 or not callable(row[1]) for row in rows):
            raise ValueError("Invalid callback inventory")
        keys=[k for k,_ in rows]
        if len(set(keys))!=len(keys) or any(k in self._callbacks for k in keys):raise ValueError("Duplicate callback")
        self._callbacks.update(rows)
        return tuple(keys)

    def defer(self,key,callback):
        self.register_many([(key,callback)])
        return key

    def defer_call(self,key,callback,*args,**kwargs):
        if not callable(callback):raise TypeError("Expected callback")
        return self.defer(key,partial(callback,*args,**kwargs))

    def cancel(self,key):
        self._check()
        return self._callbacks.pop(key,None) is not None

    def pending(self):
        self._check()
        return tuple(self._callbacks)

    def remaining(self):
        self._check()
        return self.maximum-len(self._callbacks)

    @asynccontextmanager
    async def savepoint(self):
        self._check()
        previous=dict(self._callbacks)
        try:
            async with async_savepoint_scope(self.session):
                yield self
        except BaseException:
            self._callbacks=previous
            raise

    def _seal(self):
        self._check()
        self._state="sealed"
        rows=tuple(self._callbacks.items())
        self._callbacks.clear()
        return rows

    def _discard(self):
        self._callbacks.clear()
        self._state="discarded"


async def _execute(rows):
    results={};failures=[]
    for key,callback in rows:
        try:
            value=callback()
            if not isawaitable(value):raise TypeError("Expected asynchronous commit callback")
            results[key]=await value
        except Exception as exc:
            failures.append(exc)
    if failures:raise ExceptionGroup("Transaction committed; callback failure",failures)
    return results


@asynccontextmanager
async def async_commit_transaction(factory,*,maximum=100):
    hooks=None
    try:
        async with async_transaction(factory) as session:
            transaction=session.get_transaction()
            hooks=AsyncCommitHooks(session,maximum=maximum)
            yield session,hooks
            if not transaction.is_active or session.get_transaction() is not transaction:
                raise RuntimeError("Callback ended its transaction")
            rows=hooks._seal()
    except BaseException:
        if hooks is not None:hooks._discard()
        raise
    else:
        hooks._state="committed"
        await _execute(rows)


async def run_async_commit_transaction(factory,operation,*,maximum=100):
    async with async_commit_transaction(factory,maximum=maximum) as (session,hooks):
        return await async_call(operation,session,hooks)


async def run_authorized_async_commit_transaction(factory,operation,*,actor,authorize,maximum=100):
    if actor is None or not callable(authorize):raise PermissionError("Transaction denied")
    decision=authorize(actor)
    if isawaitable(decision):decision=await decision
    if decision is not True:raise PermissionError("Transaction denied")
    return await run_async_commit_transaction(factory,operation,maximum=maximum)
