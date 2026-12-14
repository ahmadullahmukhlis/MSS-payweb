"""Per-worker aggregate queue attempt telemetry without payload disclosure."""
import re,time
from sqlalchemy import select,func
from .queue_history import QueueAttempt

def worker_history(db, actor, worker, authorize, *, minutes=60, now=None):
    if not isinstance(worker,str) or not re.fullmatch(r"[a-f0-9]{32}",worker):
        raise ValueError("Invalid worker")
    if type(minutes) is not int or not 1<=minutes<=1440:
        raise ValueError("Invalid history window")
    if not callable(authorize) or actor is None or authorize(actor,worker) is not True:
        raise PermissionError("Worker history denied")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0:raise ValueError("Invalid time")
    end=stamp//60
    with db.transaction() as s:
        rows=s.execute(select(QueueAttempt.outcome,func.count(),func.sum(QueueAttempt.runtime_ms))
            .where(QueueAttempt.worker==worker,QueueAttempt.minute.between(end-minutes+1,end),
                   QueueAttempt.outcome.in_(("done","failed","retried")))
            .group_by(QueueAttempt.outcome)).all()
    counts={key:0 for key in ("done","failed","retried")}
    runtime=0
    for outcome,count,total in rows:
        counts[outcome]=count;runtime+=int(total or 0)
    attempts=sum(counts.values())
    return {"worker":worker,"minutes":minutes,"attempts":attempts,"counts":counts,
            "average_runtime_ms":round(runtime/attempts,2) if attempts else None}
