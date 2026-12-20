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

def validate_schedule(job_id,available):
    if type(job_id) is not int or not 1<=job_id<2**63 or type(available) is not int or not 0<=available<=253402300799:raise ValueError("Invalid schedule")
    return job_id,available

def eligible_for_schedule(row):
    return row is not None and row.state=="pending" and row.group_id is None

def schedule_preview(queue,job_id,available,*,actor,authorize):
    validate_schedule(job_id,available)
    if actor is None or not callable(authorize):raise PermissionError("Schedule denied")
    with queue.db.transaction() as s:
        row=s.get(Job,job_id)
        if row is None or authorize(actor,row) is not True:return {"id":job_id,"eligible":False}
        return {"id":job_id,"eligible":eligible_for_schedule(row),"previous":row.available,"target":available}

def schedule_delay(seconds,*,clock):
    import math
    if type(seconds) is not int or not 0<=seconds<=2592000:raise ValueError("Invalid delay")
    now=clock()
    if type(now) not in (int,float) or not math.isfinite(now) or now<0:raise ValueError("Invalid clock")
    return validate_schedule(1,math.ceil(now)+seconds)[1]

def validate_batch(items):
    if not isinstance(items,(list,tuple)) or not 1<=len(items)<=100:raise ValueError("Invalid batch")
    rows=tuple(validate_schedule(i,t) for i,t in items)
    if len({i for i,t in rows})!=len(rows):raise ValueError("Duplicate job ID")
    return rows

def preview_batch(queue,items,*,actor,authorize):
    return tuple(schedule_preview(queue,i,t,actor=actor,authorize=authorize) for i,t in validate_batch(items))

def reschedule_confirmed(queue,job_id,available,*,actor,authorize,confirmed):
    validate_schedule(job_id,available)
    if confirmed is not True or actor is None or not callable(authorize):raise PermissionError("Schedule denied")
    return reschedule(queue,job_id,available,actor=actor,authorize=authorize)

def reschedule_batch(queue,items,*,actor,authorize,confirmed):
    rows=validate_batch(items)
    if confirmed is not True or actor is None or not callable(authorize):raise PermissionError("Schedule denied")
    return tuple({"id":i,"applied":reschedule_confirmed(queue,i,t,actor=actor,authorize=authorize,confirmed=True)} for i,t in rows)

def schedule_report(results):
    rows=tuple(results)
    return {"count":len(rows),"applied":tuple(r["id"] for r in rows if r["applied"] is True),"skipped":tuple(r["id"] for r in rows if r["applied"] is not True)}

def reschedule_report(queue,items,**options):
    return schedule_report(reschedule_batch(queue,items,**options))
