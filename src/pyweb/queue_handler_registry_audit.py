from sqlalchemy import select,func
from .queue import Job

def unregistered_jobs(queue,*,limit=100):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
    with queue.db.transaction() as s:
        stmt=select(Job.name,func.count()).where(Job.state.in_(("pending","waiting","running"))).group_by(Job.name)
        if queue.handlers:stmt=stmt.where(Job.name.not_in(tuple(queue.handlers)))
        return dict(s.execute(stmt.order_by(Job.name).limit(limit)).all())

def registered_names(queue):
    return tuple(sorted(queue.handlers))

def has_handler(queue,name):
    return isinstance(name,str) and name in queue.handlers

def missing_handlers(queue,names):
    return tuple(sorted(set(names)-set(registered_names(queue))))

def require_handlers(queue,names):
    missing=missing_handlers(queue,names)
    if missing:raise ValueError("Required queue handlers missing")
    return True

def unused_handlers(queue,names):
    return tuple(sorted(set(registered_names(queue))-set(names)))

def registry_coverage(queue,expected):
    expected=set(expected)
    registered=set(registered_names(queue))
    return {"required":len(expected),"registered":len(expected & registered),"missing":len(expected-registered),"extra":len(registered-expected)}

def orphan_job_count(queue,*,limit=100):
    return sum(unregistered_jobs(queue,limit=limit).values())

def orphan_handler_names(queue,*,limit=100):
    return tuple(sorted(unregistered_jobs(queue,limit=limit)))

def orphan_registry_report(queue,*,limit=100):
    missing=unregistered_jobs(queue,limit=limit)
    return {"registered_handlers":len(registered_names(queue)),"orphan_handlers":len(missing),"orphan_jobs":sum(missing.values()),"sample":missing,"limit":limit}

def registry_ready(queue,required=()):
    return not missing_handlers(queue,required) and not unregistered_jobs(queue,limit=1)
