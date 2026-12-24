"""Cumulative ORM flush budgets within an owned transaction.

Counts ORM object operations, not SQL rows or database cascades. This is an
application resource guard, not a database authorization boundary.
"""
from contextlib import contextmanager
from types import MappingProxyType
from sqlalchemy import event
from .database_session_cleanliness_contract import pending_changes
from .orm_tools import sync_call

CATEGORIES=("new","dirty","deleted")

class FlushBudgetExceeded(RuntimeError):
    pass

class FlushBudget:
    def __init__(self,limits,*,maximum_flushes=100,net_only=True):
        if (not isinstance(limits,dict) or not limits or not limits.keys()<=set(CATEGORIES)
                or any(type(v) is not int or not 0<=v<=1000000 for v in limits.values())
                or type(maximum_flushes) is not int or not 1<=maximum_flushes<=10000
                or type(net_only) is not bool):
            raise ValueError("Invalid flush budget")
        self.limits=MappingProxyType(dict(limits))
        self.maximum_flushes=maximum_flushes
        self.net_only=net_only
        self._active=False
        self._started=False
        self._used={k:0 for k in CATEGORIES}
        self._flushes=0
        self._denied=False

    def report(self):
        return {"used":dict(self._used),"flushes":self._flushes,"denied":self._denied,
                "remaining":{k:v-self._used[k] for k,v in self.limits.items()},
                "remaining_flushes":self.maximum_flushes-self._flushes}

    def _before_flush(self,session,context,instances):
        counts=pending_changes(session,net_only=self.net_only)
        if self._denied or self._flushes>=self.maximum_flushes or any(
            self._used[k]+counts[k]>v for k,v in self.limits.items()):
            self._denied=True
            raise FlushBudgetExceeded("ORM flush budget exceeded")
        self._flushes+=1
        for k in CATEGORIES:self._used[k]+=counts[k]

    def _before_commit(self,session):
        if self._denied:raise FlushBudgetExceeded("ORM flush budget exceeded")

    @contextmanager
    def transaction(self,session):
        if self._started or session.in_transaction():
            raise RuntimeError("Fresh budget and idle session required")
        self._started=True
        self._active=True
        flush=self._before_flush;commit=self._before_commit
        event.listen(session,"before_flush",flush)
        event.listen(session,"before_commit",commit)
        try:
            with session.begin():
                yield session
        finally:
            event.remove(session,"before_commit",commit)
            event.remove(session,"before_flush",flush)
            self._active=False

    def run(self,session,callback):
        if not callable(callback):raise TypeError("Expected operation")
        with self.transaction(session):
            return sync_call(callback,session)
