"""Bounded owner-scoped agent run management without exposing prompts or outputs."""
import re
from sqlalchemy import select,delete,func
from .persistent_agent_runs import AgentRuns,AgentRun

def run_page(runs,owner,*,after=None,limit=50,state=None,updated_since=None,updated_before=None,descending=False):
    if not isinstance(runs,AgentRuns) or not isinstance(owner,str) or not 1<=len(owner)<=160:raise ValueError("Invalid owner")
    if type(limit) is not int or not 1<=limit<=100 or (after is not None and (not isinstance(after,str) or not re.fullmatch(r"[a-f0-9]{32}",after))):raise ValueError("Invalid page")
    if state not in (None,"pending","running","completed","failed"):raise ValueError("Invalid state")
    if updated_since is not None and (type(updated_since) is not int or not 0<=updated_since<2**63):raise ValueError('Invalid updated cutoff')
    if updated_before is not None and (type(updated_before) is not int or not 0<=updated_before<2**63):raise ValueError("Invalid updated cutoff")
    if updated_since is not None and updated_before is not None and updated_since>=updated_before:raise ValueError("Invalid updated window")
    if type(descending) is not bool:raise ValueError("Invalid sort direction")
    stmt=select(AgentRun.id,AgentRun.state,AgentRun.updated).where(AgentRun.owner==owner)
    if state is not None:stmt=stmt.where(AgentRun.state==state)
    if updated_since is not None:stmt=stmt.where(AgentRun.updated>=updated_since)
    if updated_before is not None:stmt=stmt.where(AgentRun.updated<updated_before)
    if after is not None:stmt=stmt.where(AgentRun.id<after if descending else AgentRun.id>after)
    ordering=AgentRun.id.desc() if descending else AgentRun.id.asc()
    with runs.db.transaction() as s:rows=s.execute(stmt.order_by(ordering).limit(limit+1)).all()
    return {"runs":[{"id":i,"state":v,"updated":t} for i,v,t in rows[:limit]],"next_after":rows[limit-1][0] if len(rows)>limit else None}

def delete_run(runs,owner,identity):
    if not isinstance(runs,AgentRuns) or not isinstance(owner,str) or not 1<=len(owner)<=160 or not isinstance(identity,str) or not re.fullmatch(r"[a-f0-9]{32}",identity):
        raise ValueError("Invalid run")
    with runs.db.transaction() as s:
        return s.execute(delete(AgentRun).where(AgentRun.owner==owner,AgentRun.id==identity,
            AgentRun.state.in_(("completed","failed")))).rowcount==1


def delete_terminal_runs(runs,owner,identities):
    """Delete explicitly selected terminal runs for one trusted owner."""
    if not isinstance(runs,AgentRuns) or not isinstance(owner,str) or not 1<=len(owner)<=160:
        raise ValueError("Invalid owner")
    if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100 or any(not isinstance(i,str) or not re.fullmatch(r"[a-f0-9]{32}",i) for i in identities) or len(set(identities))!=len(identities):
        raise ValueError("Invalid run selection")
    with runs.db.transaction() as s:
        return s.execute(delete(AgentRun).where(AgentRun.owner==owner,AgentRun.id.in_(identities),
            AgentRun.state.in_(("completed","failed")))).rowcount


def prune_terminal_runs(runs,owner,*,before,limit=100,state=None):
    """Remove old completed/failed runs for one trusted owner."""
    if not isinstance(runs,AgentRuns) or not isinstance(owner,str) or not 1<=len(owner)<=160:
        raise ValueError("Invalid owner")
    if type(before) is not int or not 0<=before<2**63 or type(limit) is not int or not 1<=limit<=500:
        raise ValueError("Invalid retention budget")
    if state not in (None,"completed","failed"):raise ValueError("Invalid terminal state")
    states=("completed","failed") if state is None else (state,)
    conditions=(AgentRun.owner==owner,AgentRun.state.in_(states),AgentRun.updated<before)
    with runs.db.transaction() as s:
        ids=list(s.scalars(select(AgentRun.id).where(*conditions).order_by(AgentRun.id).limit(limit+1)))
        if not ids:return {"removed":0,"more":False}
        removed=s.execute(delete(AgentRun).where(*conditions,AgentRun.id.in_(ids[:limit]))).rowcount
        return {"removed":removed,"more":len(ids)>limit}


def run_counts(runs,owner,*,updated_since=None,updated_before=None):
    """Return counts by state, never loading output or another owner's rows."""
    if not isinstance(runs,AgentRuns) or not isinstance(owner,str) or not 1<=len(owner)<=160:
        raise ValueError("Invalid owner")
    for cutoff in (updated_since,updated_before):
        if cutoff is not None and (type(cutoff) is not int or not 0<=cutoff<2**63):raise ValueError("Invalid updated cutoff")
    if updated_since is not None and updated_before is not None and updated_since>=updated_before:raise ValueError("Invalid updated window")
    stmt=select(AgentRun.state,func.count()).where(AgentRun.owner==owner)
    if updated_since is not None:stmt=stmt.where(AgentRun.updated>=updated_since)
    if updated_before is not None:stmt=stmt.where(AgentRun.updated<updated_before)
    with runs.db.transaction() as s:
        return dict(s.execute(stmt.group_by(AgentRun.state)).all())
