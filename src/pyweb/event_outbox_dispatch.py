import json
from sqlalchemy import String, Text, Integer, select, update
from sqlalchemy.orm import Mapped, mapped_column
from .database import Model

class OutboxEvent(Model):
    __tablename__ = "pyweb_event_outbox"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    payload: Mapped[str] = mapped_column(Text)
    delivered: Mapped[int] = mapped_column(Integer, default=0)

class EventOutbox:
    def __init__(self, db, events):
        self.db, self.events = db, events
    def enqueue(self, session, name, payload):
        if not isinstance(name,str) or not 1 <= len(name) <= 160:
            raise ValueError("Invalid event")
        raw=json.dumps(payload,allow_nan=False)
        if len(raw.encode())>65536: raise ValueError("Payload too large")
        row=OutboxEvent(name=name,payload=raw,delivered=0)
        session.add(row)
        session.flush()
        return row.id
    def drain(self, limit=100):
        if type(limit) is not int or not 1<=limit<=1000: raise ValueError("Invalid limit")
        with self.db.transaction() as s:
            rows=list(s.execute(select(OutboxEvent.id,OutboxEvent.name,OutboxEvent.payload).where(OutboxEvent.delivered==0).order_by(OutboxEvent.id).limit(limit)))
        done=0
        for id,name,payload in rows:
            self.events.dispatch(name,json.loads(payload))
            with self.db.transaction() as s:
                done+=s.execute(update(OutboxEvent).where(OutboxEvent.id==id,OutboxEvent.delivered==0).values(delivered=1)).rowcount
        return done
