import time
from sqlalchemy import String,Integer,update
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.exc import IntegrityError
from .database import Model

class CircuitState(Model):
    __tablename__="pyweb_circuit_state"
    name:Mapped[str]=mapped_column(String(120),primary_key=True)
    failures:Mapped[int]=mapped_column(Integer,default=0)
    blocked_until:Mapped[int]=mapped_column(Integer,default=0)

class CircuitBreaker:
    def __init__(self,db,name,*,threshold=3,cooldown=60,clock=time.time):
        if not name or len(name)>120 or type(threshold) is not int or threshold<1 or type(cooldown) is not int or cooldown<1:raise ValueError("Invalid circuit configuration")
        self.db,self.name,self.threshold,self.cooldown,self.clock=db,name,threshold,cooldown,clock
    def permits(self):
        with self.db.transaction() as s:
            row=s.get(CircuitState,self.name)
            return row is None or row.blocked_until<=int(self.clock())
    def failure(self):
        now=int(self.clock())
        def record(s):
            row=s.get(CircuitState,self.name,with_for_update=True)
            if row is None:
                row=CircuitState(name=self.name,failures=0,blocked_until=0)
                s.add(row)
            if row.blocked_until and row.blocked_until<=now:
                row.failures=0
                row.blocked_until=0
            row.failures+=1
            if row.failures>=self.threshold:row.blocked_until=max(row.blocked_until,now+self.cooldown)
        try:
            with self.db.transaction() as s:record(s)
        except IntegrityError:
            with self.db.transaction() as s:record(s)
    def reset(self):
        with self.db.transaction() as s:
            s.execute(update(CircuitState).where(CircuitState.name==self.name).values(failures=0,blocked_until=0))
