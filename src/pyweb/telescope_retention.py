"""Bounded retention maintenance for persistent diagnostic metadata."""
import time
from sqlalchemy import select, delete
from .request_diagnostics import RequestEntry
from .watchers import WatcherEntry

def prune_batch(db, *, days=7, limit=500, now=None):
    if type(days) is not int or not 1<=days<=365 or type(limit) is not int or not 1<=limit<=1000:
        raise ValueError("Invalid retention batch")
    end=int(time.time()) if now is None else now
    if type(end) is not int or end<0:
        raise ValueError("Invalid time")
    cutoff=end-days*86400
    counts={}
    more=False
    with db.transaction() as s:
        for name,model in (("requests",RequestEntry),("watchers",WatcherEntry)):
            ids=list(s.scalars(select(model.id).where(model.recorded<cutoff).order_by(model.id).limit(limit+1)))
            more=more or len(ids)>limit
            counts[name]=s.execute(delete(model).where(model.id.in_(ids[:limit]),model.recorded<cutoff)).rowcount if ids else 0
    return {"deleted":counts,"more":more,"cutoff":cutoff}
