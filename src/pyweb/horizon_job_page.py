"""Bounded job inventory without payloads, lease credentials or error text."""
import re
from sqlalchemy import select
from .queue import Queue,Job

def job_page(queue,actor,names,authorize,*,state="failed",after=0,limit=50,available_before=None,group_id=None,min_attempts=None):
    if not isinstance(queue,Queue) or not callable(authorize):raise TypeError("Queue and policy required")
    if not isinstance(names,(tuple,list)) or not 1<=len(names)<=100 or any(not isinstance(n,str) or n not in queue.handlers for n in names) or len(set(names))!=len(names):
        raise ValueError("Invalid job names")
    if state not in ("pending","waiting","running","failed","done","cancelled"):raise ValueError("Invalid state")
    if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid page")
    if actor is None or any(authorize(actor,n) is not True for n in names):raise PermissionError("Inventory denied")
    if available_before is not None and (type(available_before) is not int or not 0<=available_before<2**63):raise ValueError("Invalid availability cutoff")
    if group_id is not None and (not isinstance(group_id,str) or not re.fullmatch(r"[a-f0-9]{32}",group_id)):raise ValueError("Invalid group identity")
    if min_attempts is not None and (type(min_attempts) is not int or not 0<=min_attempts<2**31):raise ValueError("Invalid minimum attempts")
    stmt=select(Job.id,Job.name,Job.state,Job.attempts,Job.available,Job.group_id).where(Job.id>after,Job.name.in_(names),Job.state==state)
    if available_before is not None:stmt=stmt.where(Job.available<=available_before)
    if group_id is not None:stmt=stmt.where(Job.group_id==group_id)
    if min_attempts is not None:stmt=stmt.where(Job.attempts>=min_attempts)
    stmt=stmt.order_by(Job.id).limit(limit+1)
    with queue.db.transaction() as s:rows=s.execute(stmt).all()
    return {"jobs":[dict(zip(("id","name","state","attempts","available","group_id"),row)) for row in rows[:limit]],
            "next_after":rows[limit-1][0] if len(rows)>limit else None}
