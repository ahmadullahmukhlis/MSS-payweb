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

def handler_age_slo_policy(thresholds,*,default=300):
    validate_age_threshold(default)
    if not isinstance(thresholds,dict) or len(thresholds)>1000 or any(not isinstance(k,str) or not k for k in thresholds):raise ValueError('Invalid thresholds')
    return {'default':default,'handlers':{k:validate_age_threshold(v) for k,v in thresholds.items()}}

def handler_age_slo_threshold(policy,name):
    return policy['handlers'].get(name,policy['default'])

def handler_age_slo_entry(row,policy):
    age=validate_age_threshold(row['age_seconds']);threshold=handler_age_slo_threshold(policy,row['name'])
    return {'name':row['name'],'age_seconds':age,'threshold_seconds':threshold,'breached':age>=threshold,'excess_seconds':max(0,age-threshold),'ready_count':row['ready_count']}

def handler_age_slo_entries(rows,policy):
    items=tuple(islice(rows,1001))
    if len(items)>1000 or len({r['name'] for r in items})!=len(items):raise ValueError('Invalid age inventory')
    return tuple(handler_age_slo_entry(r,policy) for r in items)

def handler_age_slo_breaches(rows,policy):
    return tuple(sorted((r for r in handler_age_slo_entries(rows,policy) if r['breached']),key=lambda r:(-r['excess_seconds'],r['name'])))

def handler_age_slo_summary(rows,policy):
    entries=handler_age_slo_entries(rows,policy);breaches=[r for r in entries if r['breached']]
    return {'handlers':len(entries),'breached':len(breaches),'ready_jobs_on_breached_handlers':sum(r['ready_count'] for r in breaches),'worst_excess_seconds':max((r['excess_seconds'] for r in breaches),default=0)}

def handler_age_slo_compliant(rows,policy):
    return not handler_age_slo_breaches(rows,policy)

def handler_age_slo_changes(before,after,policy):
    a={r['name'] for r in handler_age_slo_breaches(before,policy)};b={r['name'] for r in handler_age_slo_breaches(after,policy)}
    return {'new':tuple(sorted(b-a)),'resolved':tuple(sorted(a-b)),'ongoing':tuple(sorted(a&b))}

def handler_age_slo_report(queue,policy,*,now=None,limit=100):
    sample=pending_age(queue,now=now,limit=limit)
    return {'summary':handler_age_slo_summary(sample,policy),'breaches':handler_age_slo_breaches(sample,policy),'possibly_truncated':len(sample)==limit}

def handler_age_slo_require(rows,policy):
    report=handler_age_slo_summary(rows,policy)
    if report['breached']:raise RuntimeError('Queue age SLO breached')
    return report
