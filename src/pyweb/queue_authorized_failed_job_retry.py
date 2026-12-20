from sqlalchemy import update
from .queue import Job
import time

def retry_failed(queue,identity,actor,authorize,*,delay=0,clock=time.time):
    if type(identity) is not int or not 1<=identity<2**63 or not callable(authorize) or not callable(clock) or type(delay) is not int or not 0<=delay<=365*86400:
        raise ValueError("Invalid retry policy")
    with queue.db.transaction() as s:
        row=s.get(Job,identity)
        if row is None or row.state!="failed" or row.group_id is not None:return False
        name,attempts,available=row.name,row.attempts,row.available
        if authorize(actor,row) is not True:return False
        stamp=clock()
        if type(stamp) not in (int,float) or not 0<=stamp<2**63 or int(stamp)+delay>=2**63:raise ValueError("Invalid clock")
        return s.execute(update(Job).where(Job.id==identity,Job.state=="failed",Job.group_id.is_(None),Job.name==name,Job.attempts==attempts,Job.available==available).values(state="pending",attempts=0,error=None,available=int(stamp)+delay,lease_until=None,lease_token=None)).rowcount==1
