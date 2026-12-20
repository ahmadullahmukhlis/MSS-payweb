from sqlalchemy import select,update
from itertools import islice
from .queue import Job
import time

class Recovery:
    def __init__(self,queue):self.queue=queue
    def plan(self,name,*,after=0,limit=50):
        if not isinstance(name,str) or not 1<=len(name)<=200 or type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid recovery selection")
        with self.queue.db.transaction() as s:
            return tuple(s.scalars(select(Job.id).where(Job.name==name,Job.state=="failed",Job.id>after).order_by(Job.id).limit(limit)))
    def apply(self,name,identities,*,confirmed=False,standalone_only=False):
        if confirmed is not True:raise PermissionError("Explicit confirmation required")
        if not isinstance(name,str) or not 1<=len(name)<=200 or isinstance(identities,(str,bytes)) or type(standalone_only) is not bool:raise ValueError("Invalid recovery plan")
        raw=tuple(islice(identities,101))
        if not 1<=len(raw)<=100 or any(type(x) is not int or not 1<=x<2**63 for x in raw):raise ValueError("Invalid recovery plan")
        ids=tuple(dict.fromkeys(raw))
        if standalone_only:
            with self.queue.db.transaction() as s:
                return {i:s.execute(update(Job).where(Job.id==i,Job.name==name,Job.state=="failed",Job.group_id.is_(None)).values(state="pending",attempts=0,error=None,available=int(time.time()),lease_token=None,lease_until=None)).rowcount==1 for i in ids}
        with self.queue.db.transaction() as s:
            valid=set(s.scalars(select(Job.id).where(Job.id.in_(ids),Job.name==name,Job.state=="failed")))
        return {i:self.queue.retry(i) if i in valid else False for i in ids}
