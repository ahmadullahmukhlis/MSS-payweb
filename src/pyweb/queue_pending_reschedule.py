from sqlalchemy import update
from .queue import Job

def reschedule(queue,job_id,available,*,actor,authorize):
    if type(job_id) is not int or job_id<1 or type(available) is not int or available<0:raise ValueError("Invalid schedule")
    with queue.db.transaction() as s:
        row=s.get(Job,job_id)
        if row is None or authorize(actor,row) is not True:return False
        original=row.available
        return s.execute(update(Job).where(Job.id==job_id,Job.state=="pending",Job.group_id.is_(None),Job.available==original).values(available=available)).rowcount==1
