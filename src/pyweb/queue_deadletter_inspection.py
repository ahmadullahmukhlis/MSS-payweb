from sqlalchemy import select
from .queue import Job

class DeadLetters:
    def __init__(self,queue):
        self.queue=queue
    def list(self,*,after=0,limit=50):
        if type(after) is not int or after<0 or type(limit) is not int or not 1<=limit<=200:raise ValueError("Invalid cursor")
        with self.queue.db.transaction() as s:
            rows=s.scalars(select(Job).where(Job.state=="failed",Job.id>after).order_by(Job.id).limit(limit))
            return [{"id":r.id,"name":r.name,"attempts":r.attempts,"error":r.error} for r in rows]
    def replay(self,identities):
        ids=list(dict.fromkeys(identities))
        if not 1<=len(ids)<=100 or any(type(x) is not int or x<1 for x in ids):raise ValueError("Invalid job IDs")
        return {id:self.queue.retry(id) for id in ids}
