import time
from sqlalchemy import select,func,case
from .queue import Job

def snapshot(queue,*,clock=time.time,name=None,include_ready=False):
    if not callable(clock) or type(include_ready) is not bool or (name is not None and (not isinstance(name,str) or not 1<=len(name)<=200)):
        raise ValueError("Invalid backlog policy")
    stamp=clock()
    if type(stamp) not in (int,float) or not 0<=stamp<2**63:raise ValueError("Invalid clock")
    now=int(stamp)
    filters=[] if name is None else [Job.name==name]
    with queue.db.transaction() as session:
        counts=dict(session.execute(select(Job.state,func.count()).where(*filters).group_by(Job.state)).all())
        oldest=session.scalar(select(func.min(Job.available)).where(*filters,Job.state=="pending",Job.available<=now))
        expired=session.scalar(select(func.count()).select_from(Job).where(*filters,Job.state=="running",Job.lease_until<=now))
        result={"counts":counts,"oldest_ready_age_seconds":None if oldest is None else max(0,now-oldest),"expired_leases":expired}
        if include_ready:
            ready=session.scalar(select(func.count()).select_from(Job).where(*filters,Job.state=="pending",Job.available<=now))
            result.update(ready=ready,delayed=session.scalar(select(func.count()).select_from(Job).where(*filters,Job.state=="pending",Job.available>now)))
    return result
