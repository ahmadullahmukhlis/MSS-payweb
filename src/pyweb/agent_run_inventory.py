"""Bounded owner-scoped agent run management without exposing prompts or outputs."""
import re
from sqlalchemy import select,delete
from .persistent_agent_runs import AgentRuns,AgentRun

def run_page(runs,owner,*,after=None,limit=50,state=None,updated_since=None):
    if not isinstance(runs,AgentRuns) or not isinstance(owner,str) or not 1<=len(owner)<=160:raise ValueError("Invalid owner")
    if type(limit) is not int or not 1<=limit<=100 or (after is not None and (not isinstance(after,str) or not re.fullmatch(r"[a-f0-9]{32}",after))):raise ValueError("Invalid page")
    if state not in (None,"pending","running","completed","failed"):raise ValueError("Invalid state")
    if updated_since is not None and (type(updated_since) is not int or not 0<=updated_since<2**63):raise ValueError('Invalid updated cutoff')
    stmt=select(AgentRun.id,AgentRun.state,AgentRun.updated).where(AgentRun.owner==owner)
    if state is not None:stmt=stmt.where(AgentRun.state==state)
    if updated_since is not None:stmt=stmt.where(AgentRun.updated>=updated_since)
    if after is not None:stmt=stmt.where(AgentRun.id>after)
    with runs.db.transaction() as s:rows=s.execute(stmt.order_by(AgentRun.id).limit(limit+1)).all()
    return {"runs":[{"id":i,"state":v,"updated":t} for i,v,t in rows[:limit]],"next_after":rows[limit-1][0] if len(rows)>limit else None}

def delete_run(runs,owner,identity):
    if not isinstance(runs,AgentRuns) or not isinstance(owner,str) or not 1<=len(owner)<=160 or not isinstance(identity,str) or not re.fullmatch(r"[a-f0-9]{32}",identity):
        raise ValueError("Invalid run")
    with runs.db.transaction() as s:
        return s.execute(delete(AgentRun).where(AgentRun.owner==owner,AgentRun.id==identity,
            AgentRun.state.in_(("completed","failed")))).rowcount==1
