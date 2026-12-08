from sqlalchemy import select,func
from .queue import Job
import time

def lease_health(queue,*,max_expired=0,clock=time.time):
    if type(max_expired) is not int or max_expired<0:raise ValueError("Invalid threshold")
    now=int(clock())
    with queue.db.transaction() as s:
        expired=s.scalar(select(func.count()).select_from(Job).where(Job.state=="running",Job.lease_until<=now))
        missing=s.scalar(select(func.count()).select_from(Job).where(Job.state=="running",Job.lease_until.is_(None)))
    return {"healthy":expired+missing<=max_expired,"expired":expired,"missing":missing}
