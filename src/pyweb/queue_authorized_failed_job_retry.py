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

def validate_job_id(identity):
    if type(identity) is not int or not 1<=identity<2**63:raise ValueError("Invalid job ID")
    return identity

def validate_retry_ids(ids):
    if not isinstance(ids,(list,tuple)) or not 1<=len(ids)<=100:raise ValueError("Invalid retry batch")
    ids=tuple(validate_job_id(i) for i in ids)
    if len(set(ids))!=len(ids):raise ValueError("Duplicate job ID")
    return ids

def retry_eligible(row):
    return row is not None and row.state=="failed" and row.group_id is None

def retry_preview(queue,identity,*,actor,authorize):
    validate_job_id(identity)
    if actor is None or not callable(authorize):raise PermissionError("Retry denied")
    with queue.db.transaction() as s:
        row=s.get(Job,identity)
        if row is None or authorize(actor,row) is not True:return {"id":identity,"eligible":False}
        return {"id":identity,"eligible":retry_eligible(row)}

def preview_retries(queue,ids,*,actor,authorize):
    return tuple(retry_preview(queue,i,actor=actor,authorize=authorize) for i in validate_retry_ids(ids))

def eligible_retry_ids(rows):
    return tuple(r["id"] for r in rows if r["eligible"] is True)

def retry_confirmed(queue,identity,*,actor,authorize,confirmation):
    validate_job_id(identity)
    if type(confirmation) is not int or confirmation!=identity or actor is None or not callable(authorize):raise PermissionError("Retry denied")
    return retry_failed(queue,identity,actor,authorize)

def retry_batch(queue,ids,*,actor,authorize,confirmed):
    ids=validate_retry_ids(ids)
    if confirmed is not True or actor is None or not callable(authorize):raise PermissionError("Retry denied")
    return tuple({"id":i,"retried":retry_confirmed(queue,i,actor=actor,authorize=authorize,confirmation=i)} for i in ids)

def retry_report(results):
    rows=tuple(results)
    return {"count":len(rows),"retried":tuple(r["id"] for r in rows if r["retried"] is True),"skipped":tuple(r["id"] for r in rows if r["retried"] is not True)}

def retry_batch_report(queue,ids,**options):
    return retry_report(retry_batch(queue,ids,**options))
