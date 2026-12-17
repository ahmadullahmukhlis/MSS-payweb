from sqlalchemy import select,func
from .queue import Job
import time

def pending_age(queue,*,now=None,limit=100):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
    now=int(time.time()) if now is None else now
    with queue.db.transaction() as s:
        stmt=select(Job.name,func.min(Job.available),func.count()).where(Job.state=="pending",Job.available<=now).group_by(Job.name).order_by(func.min(Job.available),Job.name).limit(limit)
        return [{"name":name,"age_seconds":now-oldest,"ready_count":count} for name,oldest,count in s.execute(stmt)]

def validate_age_threshold(seconds):
    if type(seconds) is not int or seconds<0:raise ValueError("Invalid age threshold")
    return seconds

def overdue_handlers(rows,seconds):
    validate_age_threshold(seconds)
    return tuple(row for row in rows if row["age_seconds"]>=seconds)

def ready_jobs(rows):
    return sum(row["ready_count"] for row in rows)

def oldest_handler(rows):
    return min(rows,key=lambda row:(-row["age_seconds"],row["name"]),default=None)

def handler_age_map(rows):
    return {row["name"]:row["age_seconds"] for row in rows}

def age_buckets(rows,thresholds=(60,300,3600)):
    from bisect import bisect_right
    if not isinstance(thresholds,(tuple,list)) or len(thresholds)>100 or any(type(v) is not int or v<0 for v in thresholds) or list(thresholds)!=sorted(set(thresholds)):raise ValueError("Invalid thresholds")
    counts=[0]*(len(thresholds)+1)
    for row in rows:counts[bisect_right(thresholds,row["age_seconds"])]+=1
    return tuple(counts)

def age_summary(rows,seconds):
    rows=tuple(rows);oldest=oldest_handler(rows)
    overdue=overdue_handlers(rows,seconds)
    return {"handlers":len(rows),"ready_jobs":ready_jobs(rows),"overdue_handlers":len(overdue),"oldest_seconds":oldest["age_seconds"] if oldest else None}

def pending_age_report(queue,*,seconds=300,now=None,limit=100):
    validate_age_threshold(seconds)
    sample=pending_age(queue,now=now,limit=limit)
    return {"sample":sample,"summary":age_summary(sample,seconds),"possibly_truncated":len(sample)==limit}

def has_overdue_jobs(queue,seconds,*,now=None):
    validate_age_threshold(seconds)
    return bool(overdue_handlers(pending_age(queue,now=now,limit=1),seconds))

def assert_queue_age(queue,seconds,*,now=None):
    if has_overdue_jobs(queue,seconds,now=now):raise RuntimeError("Pending queue age threshold exceeded")
    return True
