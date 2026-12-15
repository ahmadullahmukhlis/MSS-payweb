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
