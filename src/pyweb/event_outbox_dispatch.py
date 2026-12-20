import json
from sqlalchemy import String,Text,Integer,select,update,delete,func
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model

class OutboxEvent(Model):
    __tablename__="pyweb_event_outbox"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(160))
    payload:Mapped[str]=mapped_column(Text)
    delivered:Mapped[int]=mapped_column(Integer,default=0)

class EventOutbox:
    def __init__(self,db,events):
        self.db,self.events=db,events
    def enqueue(self,session,name,payload):
        if not isinstance(name,str) or not 1<=len(name)<=160 or any(ord(c)<32 or ord(c)==127 for c in name):raise ValueError("Invalid event")
        raw=json.dumps(payload,allow_nan=False)
        if len(raw.encode())>65536:raise ValueError("Payload too large")
        row=OutboxEvent(name=name,payload=raw,delivered=0)
        session.add(row);session.flush()
        return row.id
    @staticmethod
    def _filter(name):
        if name is None:return []
        if not isinstance(name,str) or not 1<=len(name)<=160:raise ValueError("Invalid event filter")
        return [OutboxEvent.name==name]
    def drain(self,limit=100,*,name=None):
        if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
        filters=self._filter(name)
        with self.db.transaction() as s:
            rows=list(s.execute(select(OutboxEvent.id,OutboxEvent.name,OutboxEvent.payload).where(OutboxEvent.delivered==0,*filters).order_by(OutboxEvent.id).limit(limit)))
        done=0
        for identity,event_name,payload in rows:
            self.events.dispatch(event_name,json.loads(payload))
            with self.db.transaction() as s:
                done+=s.execute(update(OutboxEvent).where(OutboxEvent.id==identity,OutboxEvent.delivered==0).values(delivered=1)).rowcount
        return done
    def backlog(self,*,name=None):
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(OutboxEvent).where(OutboxEvent.delivered==0,*self._filter(name)))
    def prune_delivered(self,*,through,limit=100,confirmed=False,name=None):
        if type(confirmed) is not bool or type(through) is not int or not 0<=through<2**63 or type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid retention policy")
        if not confirmed:raise PermissionError("Explicit confirmation required")
        conditions=[OutboxEvent.delivered==1,OutboxEvent.id<=through,*self._filter(name)]
        with self.db.transaction() as s:
            ids=list(s.scalars(select(OutboxEvent.id).where(*conditions).order_by(OutboxEvent.id).limit(limit)))
            if not ids:return 0
            return s.execute(delete(OutboxEvent).where(OutboxEvent.id.in_(ids),*conditions)).rowcount
