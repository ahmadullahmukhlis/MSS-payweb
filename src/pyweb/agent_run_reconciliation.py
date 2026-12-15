"""Inspect stale running jobs and explicitly reconcile confirmed abandoned runs."""
import re,time
from sqlalchemy import select,update
from .persistent_agent_runs import AgentRuns,AgentRun

def stalled_runs(runs,actor,owner,authorize,*,before,after=None,limit=50):
    if not isinstance(runs,AgentRuns) or not callable(authorize):raise TypeError("Run service and policy required")
    if not isinstance(owner,str) or not 1<=len(owner)<=160 or type(before) is not int or before<0 or type(limit) is not int or not 1<=limit<=100:
        raise ValueError("Invalid inventory")
    if after is not None and (not isinstance(after,str) or not re.fullmatch(r"[a-f0-9]{32}",after)):raise ValueError("Invalid cursor")
    if actor is None or authorize(actor,owner,"inspect") is not True:raise PermissionError("Inventory denied")
    stmt=select(AgentRun.id,AgentRun.updated).where(AgentRun.owner==owner,AgentRun.state=="running",AgentRun.updated<=before)
    if after is not None:stmt=stmt.where(AgentRun.id>after)
    with runs.db.transaction() as s:rows=s.execute(stmt.order_by(AgentRun.id).limit(limit+1)).all()
    return {"runs":[{"id":i,"updated":t} for i,t in rows[:limit]],"next_after":rows[limit-1][0] if len(rows)>limit else None}

def reconcile_abandoned(runs,actor,owner,identity,authorize,*,expected_updated,confirm_abandoned):
    if not isinstance(runs,AgentRuns) or not callable(authorize) or not callable(confirm_abandoned):raise TypeError("Trusted reconciliation policies required")
    if not isinstance(owner,str) or not 1<=len(owner)<=160 or not isinstance(identity,str) or not re.fullmatch(r"[a-f0-9]{32}",identity) or type(expected_updated) is not int or expected_updated<0:raise ValueError("Invalid run")
    if actor is None or authorize(actor,owner,"reconcile") is not True:raise PermissionError("Reconciliation denied")
    if confirm_abandoned(owner,identity,expected_updated) is not True:raise PermissionError("Worker abandonment not confirmed")
    with runs.db.transaction() as s:
        changed=s.execute(update(AgentRun).where(AgentRun.owner==owner,AgentRun.id==identity,AgentRun.state=="running",AgentRun.updated==expected_updated)
            .values(state="failed",output='{"error":"Abandoned run reconciled"}',updated=int(time.time()))).rowcount
        return changed==1
