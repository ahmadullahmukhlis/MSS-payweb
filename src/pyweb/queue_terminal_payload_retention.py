from sqlalchemy import select,update
from .queue import Job

def redact(queue,*,before,limit=100,confirmed=False):
    if type(before) is not int or before<0 or type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid retention bounds")
    with queue.db.transaction() as s:
        condition=(Job.state.in_(("done","cancelled")),Job.available<before,Job.group_id.is_(None),Job.payload!="null")
        ids=list(s.scalars(select(Job.id).where(*condition).order_by(Job.id).limit(limit)))
        if confirmed is not True:return {"selected":ids,"redacted":0}
        count=s.execute(update(Job).where(Job.id.in_(ids),*condition).values(payload="null",error=None)).rowcount
        return {"selected":ids,"redacted":count}
