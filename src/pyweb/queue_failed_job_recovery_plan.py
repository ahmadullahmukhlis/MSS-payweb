from sqlalchemy import select
from .queue import Job

class Recovery:
    def __init__(self,queue):self.queue=queue
    def plan(self,name,*,after=0,limit=50):
        if not isinstance(name,str) or not name or type(after) is not int or after<0 or type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid recovery selection")
        with self.queue.db.transaction() as s:
            rows=s.scalars(select(Job.id).where(Job.name==name,Job.state=="failed",Job.id>after).order_by(Job.id).limit(limit))
            return tuple(rows)
    def apply(self,name,identities,*,confirmed=False):
        ids=tuple(dict.fromkeys(identities))
        if confirmed is not True:raise PermissionError("Explicit confirmation required")
        if not isinstance(name,str) or not name or not 1<=len(ids)<=100 or any(type(x) is not int or x<1 for x in ids):raise ValueError("Invalid recovery plan")
        with self.queue.db.transaction() as s:
            valid=set(s.scalars(select(Job.id).where(Job.id.in_(ids),Job.name==name,Job.state=="failed")))
        return {id:self.queue.retry(id) if id in valid else False for id in ids}
