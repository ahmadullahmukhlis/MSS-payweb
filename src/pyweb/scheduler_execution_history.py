import time
import secrets
from sqlalchemy import String,Integer,select,update
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model

class ScheduleExecution(Model):
    __tablename__="pyweb_schedule_executions"
    id:Mapped[str]=mapped_column(String(32),primary_key=True)
    name:Mapped[str]=mapped_column(String(180),index=True)
    state:Mapped[str]=mapped_column(String(20))
    started:Mapped[int]=mapped_column(Integer)
    finished:Mapped[int|None]=mapped_column(Integer,nullable=True)

class ScheduleHistory:
    def __init__(self,db,*,clock=time.time):self.db,self.clock=db,clock
    def wrap(self,name,callback):
        if not isinstance(name,str) or not 1<=len(name)<=180 or not callable(callback):raise ValueError("Invalid scheduled callback")
        def run():
            identity=secrets.token_hex(16)
            with self.db.transaction() as s:s.add(ScheduleExecution(id=identity,name=name,state="running",started=int(self.clock())))
            state="failed"
            try:
                result=callback()
                state="completed"
                return result
            finally:
                with self.db.transaction() as s:s.execute(update(ScheduleExecution).where(ScheduleExecution.id==identity).values(state=state,finished=int(self.clock())))
        return run
    def recent(self,name,limit=50):
        if type(limit) is not int or not 1<=limit<=200:raise ValueError("Invalid limit")
        with self.db.transaction() as s:
            rows=s.scalars(select(ScheduleExecution).where(ScheduleExecution.name==name).order_by(ScheduleExecution.started.desc(),ScheduleExecution.id).limit(limit))
            return [{"id":r.id,"state":r.state,"started":r.started,"finished":r.finished} for r in rows]

    def recent_by_state(self,name,state,limit=50):
        if state not in ("running","completed","failed") or type(limit) is not int or not 1<=limit<=200:raise ValueError("Invalid history selection")
        with self.db.transaction() as s:
            rows=s.scalars(select(ScheduleExecution).where(ScheduleExecution.name==name,ScheduleExecution.state==state).order_by(ScheduleExecution.started.desc(),ScheduleExecution.id).limit(limit))
            return [{"id":r.id,"state":r.state,"started":r.started,"finished":r.finished} for r in rows]

    def latest(self,name):
        return next(iter(self.recent(name,limit=1)),None)

    def state_counts(self,name,limit=50):
        from collections import Counter
        return dict(Counter(row["state"] for row in self.recent(name,limit=limit)))

    def durations(self,name,limit=50):
        return tuple(row["finished"]-row["started"] for row in self.recent(name,limit=limit) if row["finished"] is not None and row["finished"]>=row["started"])

    def success_ratio(self,name,limit=50):
        counts=self.state_counts(name,limit)
        completed=counts.get("completed",0);terminal=completed+counts.get("failed",0)
        return completed/terminal if terminal else None

    def stale_running(self,name,*,age_seconds,limit=50):
        if type(age_seconds) is not int or age_seconds<0:raise ValueError("Invalid age")
        now=int(self.clock())
        return tuple(row for row in self.recent_by_state(name,"running",limit=limit) if now-row["started"]>=age_seconds)

    def recent_failures(self,name,limit=50):
        return self.recent_by_state(name,"failed",limit=limit)

    def history_report(self,name,limit=50):
        from collections import Counter
        rows=self.recent(name,limit=limit)
        durations=[r["finished"]-r["started"] for r in rows if r["finished"] is not None and r["finished"]>=r["started"]]
        return {"count":len(rows),"states":dict(Counter(r["state"] for r in rows)),"mean_duration":sum(durations)/len(durations) if durations else None,"possibly_truncated":len(rows)==limit}

    def last_completed(self,name):
        return next(iter(self.recent_by_state(name,"completed",limit=1)),None)

    def history_names(self,*,limit=100):
        if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid name limit")
        with self.db.transaction() as s:
            return tuple(s.scalars(select(ScheduleExecution.name).distinct().order_by(ScheduleExecution.name).limit(limit)))
