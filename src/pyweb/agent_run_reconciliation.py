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

def reconciliation_selection(rows,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid selection budget")
    rows=tuple(islice(rows,maximum+1))
    if len(rows)>maximum:raise ValueError("Selection exceeds budget")
    result={}
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"id","updated"} or not isinstance(row["id"],str) or not re.fullmatch(r"[a-f0-9]{32}",row["id"]) or type(row["updated"]) is not int or row["updated"]<0 or row["id"] in result:raise ValueError("Invalid run selection")
        result[row["id"]]=row["updated"]
    return result

def reconciliation_authorize(actor,owner,authorize,action):
    from .orm_tools import sync_call
    if not isinstance(owner,str) or not 1<=len(owner)<=160 or action not in ("inspect","reconcile"):raise ValueError("Invalid scope")
    if actor is None or not callable(authorize) or sync_call(authorize,actor,owner,action) is not True:raise PermissionError("Reconciliation denied")

def reconciliation_collect(runs,actor,owner,authorize,*,before,limit=50,max_pages=10):
    if type(max_pages) is not int or not 1<=max_pages<=10:raise ValueError("Invalid page budget")
    reconciliation_authorize(actor,owner,authorize,"inspect")
    cursor=None;rows=[]
    for _ in range(max_pages):
        page=stalled_runs(runs,actor,owner,authorize,before=before,after=cursor,limit=limit)
        rows.extend(page["runs"])
        next_cursor=page["next_after"]
        if next_cursor is not None and cursor is not None and next_cursor<=cursor:raise RuntimeError("Invalid cursor progression")
        cursor=next_cursor
        if cursor is None:break
    reconciliation_selection(rows,maximum=1000)
    return {"runs":tuple(rows),"next_after":cursor}

def reconciliation_confirm(owner,rows,confirm_abandoned):
    from .orm_tools import sync_call
    selected=reconciliation_selection(rows)
    if not callable(confirm_abandoned) or any(sync_call(confirm_abandoned,owner,k,v) is not True for k,v in selected.items()):
        raise PermissionError("Abandonment not confirmed")
    return selected

def reconcile_batch(runs,actor,owner,rows,authorize,*,confirm_abandoned,clock=time.time):
    if not isinstance(runs,AgentRuns):raise TypeError("Expected runs service")
    reconciliation_authorize(actor,owner,authorize,"reconcile")
    selected=reconciliation_confirm(owner,rows,confirm_abandoned)
    now=int(clock())
    if now<0 or any(v>now for v in selected.values()):raise ValueError("Invalid clock")
    with runs.db.transaction() as s:
        for key,version in selected.items():
            changed=s.execute(update(AgentRun).where(AgentRun.owner==owner,AgentRun.id==key,AgentRun.state=="running",AgentRun.updated==version).values(state="failed",output='{"error":"Abandoned run reconciled"}',updated=now)).rowcount
            if changed!=1:raise RuntimeError("Agent run changed during reconciliation")
    return tuple(selected)

def reconciliation_dry_run(runs,actor,owner,authorize,*,before,limit=50,max_pages=10):
    page=reconciliation_collect(runs,actor,owner,authorize,before=before,limit=limit,max_pages=max_pages)
    return {"owner":owner,"before":before,**page,"complete":page["next_after"] is None}

def reconciliation_apply_plan(runs,actor,plan,authorize,*,confirm_abandoned,clock=time.time):
    if not isinstance(plan,dict) or set(plan)!={"owner","before","runs","next_after","complete"} or plan["complete"] is not True or plan["next_after"] is not None:raise ValueError("Complete plan required")
    selected=reconciliation_selection(plan["runs"])
    if type(plan["before"]) is not int or any(v>plan["before"] for v in selected.values()):raise ValueError("Invalid cutoff")
    return reconcile_batch(runs,actor,plan["owner"],plan["runs"],authorize,confirm_abandoned=confirm_abandoned,clock=clock)

def reconciliation_age_report(rows,now):
    selected=reconciliation_selection(rows,maximum=1000)
    if type(now) is not int or now<0 or any(v>now for v in selected.values()):raise ValueError("Invalid clock")
    return {k:now-v for k,v in selected.items()}

def reconciliation_oldest(rows):
    selected=reconciliation_selection(rows,maximum=1000)
    return min(selected,key=lambda k:(selected[k],k),default=None)

def reconciliation_plan_digest(plan):
    import hashlib,json
    rows=reconciliation_selection(plan["runs"],maximum=1000)
    return hashlib.sha256(json.dumps([plan["owner"],plan["before"],sorted(rows.items()),plan["next_after"]],separators=(",",":")).encode()).hexdigest()
