from sqlalchemy import select,update
from .queue import Job
from itertools import islice

def redact(queue,*,before,limit=100,confirmed=False,names=None):
    if type(before) is not int or not 0<=before<2**63 or type(limit) is not int or not 1<=limit<=1000 or type(confirmed) is not bool:raise ValueError("Invalid retention bounds")
    condition=[Job.state.in_(("done","cancelled")),Job.available<before,Job.group_id.is_(None),Job.payload!="null"]
    if names is not None:
        if isinstance(names,(str,bytes)):raise ValueError("Invalid handler selection")
        names=tuple(islice(names,101))
        if not 1<=len(names)<=100 or any(not isinstance(n,str) or not 1<=len(n)<=200 for n in names) or len(set(names))!=len(names):raise ValueError("Invalid handler selection")
        condition.append(Job.name.in_(names))
    with queue.db.transaction() as s:
        ids=list(s.scalars(select(Job.id).where(*condition).order_by(Job.id).limit(limit)))
        if not confirmed or not ids:return {"selected":ids,"redacted":0}
        count=s.execute(update(Job).where(Job.id.in_(ids),*condition).values(payload="null",error=None)).rowcount
        return {"selected":ids,"redacted":count}
