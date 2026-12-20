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
