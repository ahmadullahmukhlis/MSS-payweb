from sqlalchemy import update
from .queue import Job
import time

def retry_failed(queue,identity,actor,authorize):
    if type(identity) is not int or identity<1:raise ValueError("Invalid job ID")
    with queue.db.transaction() as s:
        row=s.get(Job,identity)
        if row is None or row.state!="failed" or row.group_id is not None or authorize(actor,row) is not True:return False
        return s.execute(update(Job).where(Job.id==identity,Job.state=="failed",Job.group_id.is_(None)).values(state="pending",attempts=0,error=None,available=int(time.time()),lease_until=None,lease_token=None)).rowcount==1
