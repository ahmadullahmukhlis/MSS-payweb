import time, json, secrets
from sqlalchemy import String, Text, Integer, select, update, func, or_, and_
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model
class Job(Model):
    __tablename__='jobs'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(200))
    payload:Mapped[str]=mapped_column(Text)
    state:Mapped[str]=mapped_column(String(20),default='pending')
    attempts:Mapped[int]=mapped_column(Integer,default=0)
    available:Mapped[int]=mapped_column(Integer)
    error:Mapped[str|None]=mapped_column(Text,nullable=True)
    lease_until:Mapped[int|None]=mapped_column(Integer,nullable=True)
    lease_token:Mapped[str|None]=mapped_column(String(64),nullable=True)
class Queue:
    """At-least-once delivery. Jobs must be idempotent; lease must exceed job duration."""
    def __init__(self,db,max_attempts=3,lease_seconds=300):
        if max_attempts<1 or lease_seconds<1: raise ValueError('Invalid queue settings')
        self.db=db; self.handlers={}; self.max_attempts=max_attempts; self.lease_seconds=lease_seconds
    def register(self,name,handler): self.handlers[name]=handler
    def dispatch(self,name,payload=None,delay=0,*,session=None):
        if name not in self.handlers: raise ValueError('Unknown job')
        def insert(s): return Job.create(s,name=name,payload=json.dumps(payload),available=int(time.time())+delay).id
        if session is not None: return insert(session)
        with self.db.transaction() as s: return insert(s)
    def stats(self):
        with self.db.transaction() as s: return dict(s.execute(select(Job.state,func.count()).group_by(Job.state)).all())
    def retry(self,id):
        with self.db.transaction() as s:
            return s.execute(update(Job).where(Job.id==id,Job.state=='failed').values(state='pending',attempts=0,error=None,available=int(time.time()),lease_token=None,lease_until=None)).rowcount==1
    def once(self):
        now=int(time.time()); token=secrets.token_hex(32)
        eligible=or_(and_(Job.state=='pending',Job.available<=now),and_(Job.state=='running',Job.lease_until<=now))
        with self.db.transaction() as s:
            s.execute(update(Job).where(eligible,Job.attempts>=self.max_attempts).values(state='failed',error='AttemptLimit',lease_until=None,lease_token=None))
            job=s.scalars(select(Job).where(eligible,Job.attempts<self.max_attempts).order_by(Job.id).limit(1)).first()
            if not job: return False
            id,name,payload,attempts=job.id,job.name,job.payload,job.attempts+1
            changed=s.execute(update(Job).where(Job.id==id,eligible,Job.attempts<self.max_attempts).values(state='running',attempts=Job.attempts+1,lease_until=now+self.lease_seconds,lease_token=token)).rowcount
            if not changed: return False
        try: self.handlers[name](json.loads(payload))
        except Exception as exc:
            values=dict(state='failed' if attempts>=self.max_attempts else 'pending',available=int(time.time())+min(60,2**attempts),error=type(exc).__name__)
        else: values=dict(state='done',error=None)
        with self.db.transaction() as s:
            s.execute(update(Job).where(Job.id==id,Job.lease_token==token,Job.state=='running').values(**values,lease_token=None,lease_until=None))
        return True
    def work(self):
        while True:
            if not self.once(): time.sleep(1)
