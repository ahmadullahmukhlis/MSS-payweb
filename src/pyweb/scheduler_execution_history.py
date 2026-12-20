import time
import secrets
from sqlalchemy import String,Integer,select,update,delete,func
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
    def __init__(self,db,*,clock=time.time):
        if not callable(clock):raise ValueError("Invalid clock")
        self.db,self.clock=db,clock
    def _now(self):
        value=self.clock()
        if type(value) not in (int,float) or not 0<=value<2**63:raise ValueError("Invalid clock")
        return int(value)
    @staticmethod
    def _name(name):
        if not isinstance(name,str) or not 1<=len(name)<=180:raise ValueError("Invalid task name")
        return name
    def wrap(self,name,callback):
        self._name(name)
        if not callable(callback):raise ValueError("Invalid scheduled callback")
        def run():
            identity=secrets.token_hex(16)
            started=self._now()
            with self.db.transaction() as s:s.add(ScheduleExecution(id=identity,name=name,state="running",started=started))
            state="failed"
            try:
                result=callback()
                state="completed"
                return result
            finally:
                with self.db.transaction() as s:s.execute(update(ScheduleExecution).where(ScheduleExecution.id==identity).values(state=state,finished=max(started,self._now())))
        return run
    def recent(self,name,limit=50,*,state=None):
        self._name(name)
        if type(limit) is not int or not 1<=limit<=200 or state not in (None,"running","completed","failed"):raise ValueError("Invalid history selection")
        stmt=select(ScheduleExecution).where(ScheduleExecution.name==name)
        if state is not None:stmt=stmt.where(ScheduleExecution.state==state)
        with self.db.transaction() as s:
            rows=s.scalars(stmt.order_by(ScheduleExecution.started.desc(),ScheduleExecution.id).limit(limit))
            return [{"id":r.id,"state":r.state,"started":r.started,"finished":r.finished} for r in rows]
    def counts(self,name):
        with self.db.transaction() as s:
            return dict(s.execute(select(ScheduleExecution.state,func.count()).where(ScheduleExecution.name==self._name(name)).group_by(ScheduleExecution.state)).all())
    def prune(self,name,*,before,limit=100,confirmed=False):
        self._name(name)
        if type(before) is not int or not 0<=before<2**63 or type(limit) is not int or not 1<=limit<=1000 or type(confirmed) is not bool:raise ValueError("Invalid retention policy")
        if not confirmed:raise PermissionError("Confirmation required")
        criteria=[ScheduleExecution.name==name,ScheduleExecution.state.in_(("completed","failed")),ScheduleExecution.finished<before]
        with self.db.transaction() as s:
            ids=list(s.scalars(select(ScheduleExecution.id).where(*criteria).order_by(ScheduleExecution.finished,ScheduleExecution.id).limit(limit)))
            if not ids:return 0
            return s.execute(delete(ScheduleExecution).where(ScheduleExecution.id.in_(ids),*criteria)).rowcount
