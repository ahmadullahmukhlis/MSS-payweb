from sqlalchemy import update
from .queue import Job
from .orm_tools import sync_call

def cancel(queue,job_id,*,authorize,actor):
    if type(job_id) is not int or job_id<1:raise ValueError("Invalid job ID")
    with queue.db.transaction() as s:
        row=s.get(Job,job_id)
        if row is None or sync_call(authorize,actor,row) is not True:return False
        return s.execute(update(Job).where(Job.id==job_id,Job.group_id.is_(None),Job.state=="pending").values(state="cancelled",lease_until=None,lease_token=None)).rowcount==1

def validate_job_ids(ids):
    if not isinstance(ids,(list,tuple)) or not 1<=len(ids)<=100 or any(type(i) is not int or i<1 for i in ids) or len(set(ids))!=len(ids):raise ValueError("Invalid job selection")
    return tuple(ids)

def cancellation_preview(queue,job_id,*,authorize,actor):
    validate_job_ids([job_id])
    with queue.db.transaction() as s:
        row=s.get(Job,job_id)
        if row is None or sync_call(authorize,actor,row) is not True:return None
        return {"id":job_id,"eligible":row.state=="pending" and row.group_id is None}

def preview_cancellations(queue,ids,*,authorize,actor):
    return tuple(r for i in validate_job_ids(ids) if (r:=cancellation_preview(queue,i,authorize=authorize,actor=actor)) is not None)

def eligible_ids(previews):
    return tuple(r["id"] for r in previews if r["eligible"] is True)

def cancel_confirmed(queue,job_id,*,authorize,actor,confirmed=False):
    if confirmed is not True:raise PermissionError("Explicit confirmation required")
    return cancel(queue,job_id,authorize=authorize,actor=actor)

def cancel_many(queue,ids,*,authorize,actor,confirmed=False):
    if confirmed is not True:raise PermissionError("Explicit confirmation required")
    return {i:cancel_confirmed(queue,i,authorize=authorize,actor=actor,confirmed=True) for i in validate_job_ids(ids)}

def cancelled_ids(results):
    return tuple(i for i,v in results.items() if v is True)

def uncancelled_ids(results):
    return tuple(i for i,v in results.items() if v is not True)

def cancellation_report(results):
    return {"selected":len(results),"cancelled":cancelled_ids(results),"not_cancelled":uncancelled_ids(results)}

def cancel_many_report(queue,ids,*,authorize,actor,confirmed=False):
    return cancellation_report(cancel_many(queue,ids,authorize=authorize,actor=actor,confirmed=confirmed))

