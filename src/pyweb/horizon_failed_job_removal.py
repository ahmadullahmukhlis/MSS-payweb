"""Remove explicitly selected failed standalone jobs without touching live work."""
from sqlalchemy import select,delete
from .queue import Queue,Job

def forget_failed_jobs(queue,actor,identities,authorize):
    if not isinstance(queue,Queue) or not callable(authorize):
        raise TypeError("Queue and explicit authorization required")
    if actor is None:raise PermissionError("Removal denied")
    if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100 or any(type(i) is not int or not 1<=i<2**63 for i in identities) or len(set(identities))!=len(identities):
        raise ValueError("Invalid job selection")
    condition=(Job.id.in_(identities),Job.state=="failed",Job.group_id.is_(None))
    with queue.db.transaction() as s:
        rows=s.execute(select(Job.id,Job.name).where(*condition).order_by(Job.id).with_for_update()).all()
        if len(rows)!=len(identities) or any(authorize(actor,i,name) is not True for i,name in rows):
            raise PermissionError("Job selection unavailable")
        removed=s.execute(delete(Job).where(*condition)).rowcount
        if removed!=len(identities):raise RuntimeError("Concurrent job state change")
    return {"removed":removed}
