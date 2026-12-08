from sqlalchemy import select,func
from .queue import Job
import time

def pending_age(queue,*,now=None,limit=100):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
    now=int(time.time()) if now is None else now
    with queue.db.transaction() as s:
        stmt=select(Job.name,func.min(Job.available),func.count()).where(Job.state=="pending",Job.available<=now).group_by(Job.name).order_by(func.min(Job.available),Job.name).limit(limit)
        return [{"name":name,"age_seconds":now-oldest,"ready_count":count} for name,oldest,count in s.execute(stmt)]
