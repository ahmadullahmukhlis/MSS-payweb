"""Inspect selected worker registrations without revealing unrelated fleet data."""
import time,re
from sqlalchemy import select
from .queue_supervision import Worker
def worker_selection(db,actor,identities,authorize,*,now=None):
    if not callable(authorize):raise TypeError("Explicit worker policy required")
    if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100 or any(not isinstance(i,str) or not re.fullmatch(r"[a-f0-9]{32}",i) for i in identities) or len(set(identities))!=len(identities):
        raise ValueError("Invalid worker selection")
    if actor is None or any(authorize(actor,i) is not True for i in identities):raise PermissionError("Worker selection denied")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0:raise ValueError("Invalid time")
    with db.transaction() as s:
        rows=list(s.scalars(select(Worker).where(Worker.id.in_(identities))))
        result={r.id:{"id":r.id,"state":"stale" if r.state!="stopped" and r.expires<=stamp else r.state,"pause_requested":r.paused,"last_seen":r.seen,"expires":r.expires} for r in rows}
    return {"workers":[result[i] for i in identities if i in result],"missing":[i for i in identities if i not in result]}
