"""Cancel a pending agent run before a worker can claim it."""
import re,time
from sqlalchemy import update
from .persistent_agent_runs import AgentRuns,AgentRun
def cancel_pending_run(runs,owner,identity):
    if not isinstance(runs,AgentRuns):raise TypeError("AgentRuns required")
    if not isinstance(owner,str) or not 1<=len(owner)<=160 or not isinstance(identity,str) or not re.fullmatch(r"[a-f0-9]{32}",identity):raise ValueError("Invalid run")
    with runs.db.transaction() as s:
        return s.execute(update(AgentRun).where(AgentRun.owner==owner,AgentRun.id==identity,AgentRun.state=="pending")
            .values(state="failed",output='{"error":"Cancelled before execution"}',updated=int(time.time()))).rowcount==1
