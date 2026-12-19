from sqlalchemy import select,func
from .queue import Job
import time
from itertools import islice

def pending_age(queue,*,now=None,limit=100,names=None,minimum_age=0):
    if type(limit) is not int or not 1<=limit<=1000 or type(minimum_age) is not int or not 0<=minimum_age<2**63:raise ValueError("Invalid age report policy")
    now=int(time.time()) if now is None else now
    if type(now) is not int or not 0<=now<2**63:raise ValueError("Invalid report time")
    stmt=select(Job.name,func.min(Job.available),func.count()).where(Job.state=="pending",Job.available<=now)
    if names is not None:
        if isinstance(names,(str,bytes)):raise ValueError("Invalid names")
        names=tuple(islice(names,101))
        if not 1<=len(names)<=100 or any(not isinstance(n,str) or not 1<=len(n)<=200 for n in names) or len(set(names))!=len(names):raise ValueError("Invalid names")
        stmt=stmt.where(Job.name.in_(names))
    stmt=stmt.group_by(Job.name).having(func.min(Job.available)<=now-minimum_age).order_by(func.min(Job.available),Job.name).limit(limit)
    with queue.db.transaction() as s:
        return [{"name":name,"age_seconds":now-oldest,"ready_count":count} for name,oldest,count in s.execute(stmt)]
