import time
from sqlalchemy import select,func
from .queue import Job

def snapshot(queue,*,clock=time.time):
    now=int(clock())
    with queue.db.transaction() as session:
        counts=dict(session.execute(select(Job.state,func.count()).group_by(Job.state)).all())
        oldest=session.scalar(select(func.min(Job.available)).where(Job.state=="pending",Job.available<=now))
        expired=session.scalar(select(func.count()).select_from(Job).where(Job.state=="running",Job.lease_until<=now))
    return {"counts":counts,"oldest_ready_age_seconds":None if oldest is None else max(0,now-oldest),"expired_leases":expired}
