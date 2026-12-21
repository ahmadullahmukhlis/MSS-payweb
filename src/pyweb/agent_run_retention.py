"""Explicit bounded retention of terminal agent-run records."""
from sqlalchemy import select,delete
from .persistent_agent_runs import AgentRuns,AgentRun
def prune_terminal_runs(runs,actor,owner,authorize,*,before,limit=100):
    if not isinstance(runs,AgentRuns) or not callable(authorize):
        raise TypeError("Run service and explicit policy required")
    if not isinstance(owner,str) or not 1<=len(owner)<=160 or type(before) is not int or before<0 or type(limit) is not int or not 1<=limit<=500:
        raise ValueError("Invalid retention options")
    if actor is None or authorize(actor,owner,before) is not True:
        raise PermissionError("Retention denied")
    condition=(AgentRun.owner==owner,AgentRun.state.in_(("completed","failed")),AgentRun.updated<before)
    with runs.db.transaction() as s:
        ids=list(s.scalars(select(AgentRun.id).where(*condition).order_by(AgentRun.id).limit(limit+1)))
        if not ids:return {"removed":0,"more":False}
        count=s.execute(delete(AgentRun).where(*condition,AgentRun.id.in_(ids[:limit]))).rowcount
        return {"removed":count,"more":len(ids)>limit}

def retention_options(owner,before,limit):
    if not isinstance(owner,str) or not 1<=len(owner)<=160 or type(before) is not int or before<0 or type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid retention options")
    return owner,before,limit

def retention_permission(actor,owner,before,authorize):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,owner,before) is not True:raise PermissionError("Retention denied")

def retention_selection(rows):
    import re
    from itertools import islice
    rows=tuple(islice(rows,501))
    if len(rows)>500:raise ValueError("Selection too large")
    result={}
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"id","state","updated"} or not isinstance(row["id"],str) or not re.fullmatch(r"[a-f0-9]{32}",row["id"]) or row["state"] not in ("completed","failed") or type(row["updated"]) is not int or row["updated"]<0 or row["id"] in result:raise ValueError("Invalid retention row")
        result[row["id"]]=dict(row)
    return result

def retention_plan(runs,actor,owner,authorize,*,before,limit=100):
    retention_options(owner,before,limit);retention_permission(actor,owner,before,authorize)
    if not isinstance(runs,AgentRuns):raise TypeError("Expected runs service")
    with runs.db.transaction() as s:
        rows=s.execute(select(AgentRun.id,AgentRun.state,AgentRun.updated).where(AgentRun.owner==owner,AgentRun.state.in_(("completed","failed")),AgentRun.updated<before).order_by(AgentRun.updated,AgentRun.id).limit(limit+1)).all()
    items=tuple({"id":i,"state":state,"updated":t} for i,state,t in rows[:limit])
    retention_selection(items)
    return {"owner":owner,"before":before,"items":items,"more":len(rows)>limit}

def retention_protect(plan,protected):
    if not isinstance(protected,(tuple,list,set,frozenset)) or len(protected)>500:raise ValueError("Invalid protected selection")
    rows=retention_selection(plan["items"])
    return {**plan,"items":tuple(row for i,row in rows.items() if i not in protected)}

def retention_report(plan):
    from collections import Counter
    rows=retention_selection(plan["items"])
    return {"count":len(rows),"states":dict(Counter(row["state"] for row in rows.values())),"more":plan["more"]}

def retention_plan_digest(plan):
    import hashlib,json
    rows=retention_selection(plan["items"])
    return hashlib.sha256(json.dumps([plan["owner"],plan["before"],sorted(rows.items())],sort_keys=True,separators=(",",":")).encode()).hexdigest()

def retention_apply(runs,actor,plan,authorize,*,confirm):
    from .orm_tools import sync_call
    if not isinstance(runs,AgentRuns):raise TypeError("Expected runs service")
    owner,before,_=retention_options(plan["owner"],plan["before"],500)
    retention_permission(actor,owner,before,authorize)
    rows=retention_selection(plan["items"])
    if not callable(confirm) or sync_call(confirm,retention_plan_digest(plan)) is not True:raise PermissionError("Retention confirmation required")
    if any(row["updated"]>=before for row in rows.values()):raise ValueError("Invalid retention cutoff")
    with runs.db.transaction() as s:
        for key,row in rows.items():
            changed=s.execute(delete(AgentRun).where(AgentRun.id==key,AgentRun.owner==owner,AgentRun.state==row["state"],AgentRun.updated==row["updated"])).rowcount
            if changed!=1:raise RuntimeError("Retention selection changed")
    return len(rows)

def retention_age_cutoff(now,seconds):
    if type(now) is not int or type(seconds) is not int or not 0<=seconds<=now:raise ValueError("Invalid retention age")
    return now-seconds

def retention_plan_for_age(runs,actor,owner,authorize,*,now,seconds,limit=100):
    return retention_plan(runs,actor,owner,authorize,before=retention_age_cutoff(now,seconds),limit=limit)
