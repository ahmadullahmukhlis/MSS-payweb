"""Aggregate correlated diagnostic events without exposing sensitive payloads."""
import re
from sqlalchemy import select,func
from .watchers import WatcherEntry
from .watcher_hooks import ACTIONS

def trace_summary(db, actor, correlation, authorize):
    if not isinstance(correlation,str) or not re.fullmatch(r"[a-f0-9]{32}",correlation):
        raise ValueError("Invalid correlation")
    if actor is None or not callable(authorize) or authorize(actor,correlation) is not True:
        raise PermissionError("Trace access denied")
    with db.transaction() as s:
        rows=s.execute(select(WatcherEntry.kind,WatcherEntry.outcome,func.count(),
                func.sum(WatcherEntry.duration_ms),func.max(WatcherEntry.duration_ms))
            .where(WatcherEntry.correlation==correlation,WatcherEntry.kind.in_(tuple(ACTIONS)),
                   WatcherEntry.outcome.in_(("ok","error")))
            .group_by(WatcherEntry.kind,WatcherEntry.outcome)
            .order_by(WatcherEntry.kind,WatcherEntry.outcome)).all()
    return {"correlation":correlation,"events":sum(row[2] for row in rows),
            "errors":sum(row[2] for row in rows if row[1]=="error"),
            "groups":[{"kind":kind,"outcome":outcome,"events":count,
                       "total_duration_ms":int(total or 0),"max_duration_ms":maximum}
                      for kind,outcome,count,total,maximum in rows]}
