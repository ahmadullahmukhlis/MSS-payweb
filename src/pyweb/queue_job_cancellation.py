from sqlalchemy import update
from .queue import Job

def cancel(queue,job_id,*,authorize,actor):
    if type(job_id) is not int or job_id<1:raise ValueError("Invalid job ID")
    with queue.db.transaction() as s:
        row=s.get(Job,job_id)
        if row is None or authorize(actor,row) is not True:return False
        return s.execute(update(Job).where(Job.id==job_id,Job.group_id.is_(None),Job.state=="pending").values(state="cancelled",lease_until=None,lease_token=None)).rowcount==1
