from sqlalchemy import select,func
from .queue import Job
ACTIVE=("pending","waiting","running")

def audit_page(queue,*,limit=100,after=None,states=ACTIVE):
    if type(limit) is not int or not 1<=limit<=1000 or (after is not None and (not isinstance(after,str) or not 1<=len(after)<=200)) or not isinstance(states,(tuple,list)) or not 1<=len(states)<=3 or any(not isinstance(state,str) or state not in ACTIVE for state in states) or len(set(states))!=len(states):
        raise ValueError("Invalid audit page")
    registered=tuple(queue.handlers)
    with queue.db.transaction() as s:
        stmt=select(Job.name,func.count()).where(Job.state.in_(states)).group_by(Job.name)
        if registered: stmt=stmt.where(Job.name.not_in(registered))
        if after is not None: stmt=stmt.where(Job.name>after)
        rows=s.execute(stmt.order_by(Job.name).limit(limit+1)).all()
    items=dict(rows[:limit])
    return {"items":items,"next_cursor":rows[limit-1][0] if len(rows)>limit else None}

def unregistered_jobs(queue,*,limit=100):
    return audit_page(queue,limit=limit)["items"]

def _handler_names(names):
    from itertools import islice
    if isinstance(names,(str,bytes)):raise ValueError("Expected handler collection")
    rows=tuple(islice(names,10001))
    if len(rows)>10000 or any(not isinstance(n,str) or not 1<=len(n)<=200 for n in rows):raise ValueError("Invalid handler inventory")
    return set(rows)

def registered_names(queue):
    return tuple(sorted(queue.handlers))

def has_handler(queue,name):
    return isinstance(name,str) and name in queue.handlers

def missing_handlers(queue,names):
    return tuple(sorted(_handler_names(names)-set(registered_names(queue))))

def require_handlers(queue,names):
    missing=missing_handlers(queue,names)
    if missing:raise ValueError("Required queue handlers missing")
    return True

def unused_handlers(queue,names):
    return tuple(sorted(set(registered_names(queue))-_handler_names(names)))

def registry_coverage(queue,expected):
    expected=_handler_names(expected)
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
