import json
import secrets
import time
from sqlalchemy import String,Text,Integer,update
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model

class AgentRun(Model):
    __tablename__="pyweb_agent_runs"
    id:Mapped[str]=mapped_column(String(32),primary_key=True)
    owner:Mapped[str]=mapped_column(String(160),index=True)
    state:Mapped[str]=mapped_column(String(20))
    output:Mapped[str|None]=mapped_column(Text,nullable=True)
    updated:Mapped[int]=mapped_column(Integer)

class AgentRuns:
    def __init__(self,db):self.db=db
    def start(self,owner):
        if not isinstance(owner,str) or not 1<=len(owner)<=160:raise ValueError("Invalid owner")
        identity=secrets.token_hex(16)
        with self.db.transaction() as s:s.add(AgentRun(id=identity,owner=owner,state="pending",updated=int(time.time())))
        return identity
    def claim(self,owner,identity):
        return self._transition(owner,identity,"pending","running",None)
    def heartbeat(self,owner,identity):
        """Refresh a running job's timestamp without altering its output."""
        import re
        if not isinstance(owner,str) or not 1<=len(owner)<=160 or not isinstance(identity,str) or not re.fullmatch(r"[a-f0-9]{32}",identity):
            raise ValueError("Invalid run")
        with self.db.transaction() as s:
            return s.execute(update(AgentRun).where(AgentRun.owner==owner,AgentRun.id==identity,AgentRun.state=="running")
                .values(updated=int(time.time()))).rowcount==1

    def fail_stale(self,owner,identity,*,before):
        """Mark a stale running job failed without reclaiming its execution."""
        import re
        if not isinstance(owner,str) or not 1<=len(owner)<=160 or not isinstance(identity,str) or not re.fullmatch(r"[a-f0-9]{32}",identity):
            raise ValueError("Invalid run")
        now=int(time.time())
        if type(before) is not int or not 0<=before<=now:raise ValueError("Invalid stale cutoff")
        with self.db.transaction() as s:
            return s.execute(update(AgentRun).where(AgentRun.owner==owner,AgentRun.id==identity,
                AgentRun.state=="running",AgentRun.updated<before)
                .values(state="failed",output='{"error":"Agent execution timed out"}',updated=now)).rowcount==1

    def finish(self,owner,identity,output,*,failed=False):
        if type(failed) is not bool:raise ValueError("Invalid outcome")
        try:raw=json.dumps(output,allow_nan=False)
        except (TypeError,ValueError,RecursionError):raise ValueError("Invalid agent output") from None
        if len(raw.encode())>65536:raise ValueError("Output too large")
        return self._transition(owner,identity,"running","failed" if failed else "completed",raw)
    def _transition(self,owner,identity,expected,target,output):
        with self.db.transaction() as s:
            return s.execute(update(AgentRun).where(AgentRun.id==identity,AgentRun.owner==owner,AgentRun.state==expected).values(state=target,output=output,updated=int(time.time()))).rowcount==1
    def get(self,owner,identity):
        with self.db.transaction() as s:
            row=s.get(AgentRun,identity)
            if row is None or row.owner!=owner:return None
            return {"state":row.state,"output":None if row.output is None else json.loads(row.output),"updated":row.updated}
