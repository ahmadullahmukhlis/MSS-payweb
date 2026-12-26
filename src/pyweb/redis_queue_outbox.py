"""Transactional SQL staging for idempotent Redis job submission.

Keep Redis terminal records until the SQL acknowledgement is durable.
A purge can end the Redis idempotency window; never claim exactly-once
delivery across two independent stores. A queue's configuration and scope
must stay stable for pending submissions.
"""
from hashlib import sha256
import json
import secrets
from sqlalchemy import String,Text,Integer,Boolean,select,update,func
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model,Database
from .redis_job_queue import RedisQueue,_label,_integer
from .redis_queue_idempotent import _payload,dispatch_idempotent
from .http_json_body_strict import decode_strict_json
from .orm_tools import sync_call


class RedisOutboxEntry(Model):
    __tablename__="pyweb_redis_job_outbox"
    id:Mapped[str]=mapped_column(String(32),primary_key=True)
    queue_key:Mapped[str]=mapped_column(String(64),index=True)
    name:Mapped[str]=mapped_column(String(100))
    payload:Mapped[str]=mapped_column(Text)
    delay:Mapped[int]=mapped_column(Integer)
    max_attempts:Mapped[int]=mapped_column(Integer)
    delivered:Mapped[bool]=mapped_column(Boolean,default=False)
    job_id:Mapped[str|None]=mapped_column(String(32),nullable=True)
    __hidden__=("payload","queue_key")


class RedisOutbox:
    def __init__(self,db,queue):
        if not isinstance(db,Database) or not isinstance(queue,RedisQueue):
            raise TypeError("Database and RedisQueue required")
        self.db,self.queue=db,queue
        self.key=sha256(json.dumps(queue.keys,separators=(",",":")).encode()).hexdigest()

    def enqueue(self,session,name,payload=None,*,delay=0):
        if not session.in_transaction() or session.get_bind() is not self.db.engine:
            raise ValueError("Business transaction required")
        name=_label(name)
        if name not in self.queue.handlers:raise ValueError("Unknown job")
        delay=_integer(delay,0,365*86400)
        raw=_payload(payload,min(self.queue.max_bytes,65536))
        identity=secrets.token_hex(16)
        session.add(RedisOutboxEntry(id=identity,queue_key=self.key,name=name,payload=raw,
            delay=delay,max_attempts=self.queue.max_attempts,delivered=False))
        session.flush()
        return identity

    def pending(self):
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(RedisOutboxEntry).where(
                RedisOutboxEntry.queue_key==self.key,RedisOutboxEntry.delivered.is_(False)))

    def drain(self,*,actor,authorize,limit=100,confirmed=False):
        _integer(limit,1,100)
        if confirmed is not True or actor is None or not callable(authorize):
            raise PermissionError("Outbox drain denied")
        with self.db.transaction() as s:
            rows=s.execute(select(RedisOutboxEntry.id,RedisOutboxEntry.name,
                RedisOutboxEntry.payload,RedisOutboxEntry.delay,RedisOutboxEntry.max_attempts)
                .where(RedisOutboxEntry.queue_key==self.key,RedisOutboxEntry.delivered.is_(False))
                .order_by(RedisOutboxEntry.id).limit(limit)).all()
        if any(sync_call(authorize,actor,i,name) is not True for i,name,*_ in rows):
            raise PermissionError("Outbox drain denied")
        prepared=[]
        for i,name,raw,delay,attempts in rows:
            if attempts!=self.queue.max_attempts or name not in self.queue.handlers:
                raise ValueError("Pending queue configuration changed")
            _integer(delay,0,365*86400)
            value=decode_strict_json(raw.encode("utf-8"),max_bytes=min(self.queue.max_bytes,65536))
            _payload(value,min(self.queue.max_bytes,65536))
            prepared.append((i,name,raw,delay,attempts,value))
        outcomes=[]
        for i,name,raw,delay,attempts,value in prepared:
            # Stable random SQL identity remains unique even after outbox pruning.
            receipt=dispatch_idempotent(self.queue,name,value,key="sql-outbox:"+i,delay=delay)
            with self.db.transaction() as s:
                changed=s.execute(update(RedisOutboxEntry).where(
                    RedisOutboxEntry.id==i,RedisOutboxEntry.queue_key==self.key,
                    RedisOutboxEntry.delivered.is_(False),RedisOutboxEntry.name==name,
                    RedisOutboxEntry.payload==raw,RedisOutboxEntry.delay==delay,
                    RedisOutboxEntry.max_attempts==attempts).values(delivered=True,job_id=receipt.id)).rowcount
                if changed!=1:
                    prior=s.get(RedisOutboxEntry,i)
                    if prior is None or prior.queue_key!=self.key or not prior.delivered or prior.job_id!=receipt.id:
                        raise RuntimeError("Outbox acknowledgement changed")
            outcomes.append({"id":i,"job_id":receipt.id,"created":receipt.created})
        return {"items":tuple(outcomes),"delivered":len(outcomes)}

    def status(self,identity):
        from .redis_job_queue import _identity
        _identity(identity)
        with self.db.transaction() as s:
            row=s.get(RedisOutboxEntry,identity)
            if row is None or row.queue_key!=self.key:return None
            return {"id":row.id,"name":row.name,"delivered":row.delivered,"job_id":row.job_id}
