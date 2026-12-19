from sqlalchemy import update
from .queue import Job

def reschedule(queue,job_id,available,*,actor,authorize,expected_available=None):
    if type(job_id) is not int or not 1<=job_id<2**63 or type(available) is not int or not 0<=available<2**63 or (expected_available is not None and (type(expected_available) is not int or not 0<=expected_available<2**63)) or not callable(authorize):
        raise ValueError("Invalid schedule")
    with queue.db.transaction() as s:
        row=s.get(Job,job_id)
        if row is None or authorize(actor,row) is not True: return False
        original=row.available
        if expected_available is not None and original!=expected_available: return False
        return s.execute(update(Job).where(Job.id==job_id,Job.state=="pending",Job.group_id.is_(None),Job.available==original).values(available=available)).rowcount==1
