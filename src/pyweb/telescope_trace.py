"""Bounded, policy-gated correlation timelines over existing watchers."""
import re
from sqlalchemy import select
from .watchers import WatcherEntry

class TraceReader:
    def __init__(self, db, authorize):
        if not callable(authorize):
            raise TypeError("Authorization policy required")
        self.db, self.authorize = db, authorize

    def get(self, principal, correlation, *, limit=100, after=0):
        if not isinstance(correlation, str) or not re.fullmatch(r"[a-f0-9]{32}", correlation):
            raise ValueError("Invalid correlation")
        if type(limit) is not int or not 1 <= limit <= 500 or type(after) is not int or after < 0:
            raise ValueError("Invalid pagination")
        if self.authorize(principal, correlation) is not True:
            raise PermissionError("Trace access denied")
        stmt = (select(WatcherEntry).where(WatcherEntry.correlation == correlation,
                WatcherEntry.id > after).order_by(WatcherEntry.id).limit(limit + 1))
        with self.db.transaction() as session:
            rows = list(session.scalars(stmt))
            data = [{"id":r.id,"kind":r.kind,"action":r.action,"outcome":r.outcome,
                     "duration_ms":r.duration_ms,"status":r.status,"count":r.count,
                     "recorded":r.recorded} for r in rows[:limit]]
        return {"correlation":correlation,"events":data,
                "next_after":data[-1]["id"] if len(rows)>limit else None}
