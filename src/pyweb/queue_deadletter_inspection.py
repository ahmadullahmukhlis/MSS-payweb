from sqlalchemy import select
from itertools import islice
from .queue import Job

class DeadLetters:
    def __init__(self,queue):
        self.queue=queue
    def list(self,*,after=0,limit=50,name=None,include_error=True):
        if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=200 or type(include_error) is not bool or (name is not None and (not isinstance(name,str) or not 1<=len(name)<=200)):raise ValueError("Invalid cursor")
        stmt=select(Job).where(Job.state=="failed",Job.id>after)
        if name is not None:stmt=stmt.where(Job.name==name)
        with self.queue.db.transaction() as s:
            rows=s.scalars(stmt.order_by(Job.id).limit(limit))
            return [{"id":r.id,"name":r.name,"attempts":r.attempts,**({"error":r.error} if include_error else {})} for r in rows]
    def replay(self,identities):
        if isinstance(identities,(str,bytes)):raise ValueError("Invalid job IDs")
        raw=tuple(islice(identities,101))
        if not 1<=len(raw)<=100 or any(type(x) is not int or not 1<=x<2**63 for x in raw):raise ValueError("Invalid job IDs")
        return {identity:self.queue.retry(identity) for identity in dict.fromkeys(raw)}
