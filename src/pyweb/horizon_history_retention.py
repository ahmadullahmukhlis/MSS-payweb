"""Bounded cleanup of historical attempt telemetry, independent of queued work."""
import time
from sqlalchemy import select,delete
from .queue_history import QueueAttempt

def prune_attempts(db,*,days=30,limit=1000,now=None):
    if type(days) is not int or not 1<=days<=365 or type(limit) is not int or not 1<=limit<=10000:
        raise ValueError("Invalid retention options")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0:raise ValueError("Invalid time")
    cutoff=stamp//60-days*1440
    with db.transaction() as s:
        ids=list(s.scalars(select(QueueAttempt.id).where(QueueAttempt.minute<cutoff).order_by(QueueAttempt.id).limit(limit+1)))
        if not ids:return {"removed":0,"more":False}
        removed=s.execute(delete(QueueAttempt).where(QueueAttempt.id.in_(ids[:limit]),QueueAttempt.minute<cutoff)).rowcount
        return {"removed":removed,"more":len(ids)>limit}
