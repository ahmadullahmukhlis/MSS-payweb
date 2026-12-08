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
