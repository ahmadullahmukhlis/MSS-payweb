"""Bounded job inventory without payloads, lease credentials or error text."""
from sqlalchemy import select
from .queue import Queue,Job

def job_page(queue,actor,names,authorize,*,state="failed",after=0,limit=50,available_before=None):
    if not isinstance(queue,Queue) or not callable(authorize):raise TypeError("Queue and policy required")
    if not isinstance(names,(tuple,list)) or not 1<=len(names)<=100 or any(not isinstance(n,str) or n not in queue.handlers for n in names) or len(set(names))!=len(names):
        raise ValueError("Invalid job names")
    if state not in ("pending","waiting","running","failed","done","cancelled"):raise ValueError("Invalid state")
    if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid page")
    if actor is None or any(authorize(actor,n) is not True for n in names):raise PermissionError("Inventory denied")
    if available_before is not None and (type(available_before) is not int or not 0<=available_before<2**63):raise ValueError("Invalid availability cutoff")
    stmt=select(Job.id,Job.name,Job.state,Job.attempts,Job.available,Job.group_id).where(Job.id>after,Job.name.in_(names),Job.state==state)
    if available_before is not None:stmt=stmt.where(Job.available<=available_before)
    stmt=stmt.order_by(Job.id).limit(limit+1)
    with queue.db.transaction() as s:rows=s.execute(stmt).all()
    return {"jobs":[dict(zip(("id","name","state","attempts","available","group_id"),row)) for row in rows[:limit]],
            "next_after":rows[limit-1][0] if len(rows)>limit else None}
