from sqlalchemy import select,func
from .queue import Job

def unregistered_jobs(queue,*,limit=100):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
    with queue.db.transaction() as s:
        stmt=select(Job.name,func.count()).where(Job.state.in_(("pending","waiting","running"))).group_by(Job.name)
        if queue.handlers:stmt=stmt.where(Job.name.not_in(tuple(queue.handlers)))
        return dict(s.execute(stmt.order_by(Job.name).limit(limit)).all())
