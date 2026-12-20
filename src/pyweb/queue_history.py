"""Optional durable queue attempt telemetry; no payloads or exception text."""
import time
from sqlalchemy import String, Integer, BigInteger, select, func, delete
from sqlalchemy.orm import Mapped, mapped_column
from .database import Model


class QueueAttempt(Model):
    __tablename__='pyweb_queue_attempts'
    id:Mapped[int]=mapped_column(primary_key=True)
    worker:Mapped[str]=mapped_column(String(32))
    outcome:Mapped[str]=mapped_column(String(16))
    minute:Mapped[int]=mapped_column(Integer,index=True)
    runtime_ms:Mapped[int]=mapped_column(BigInteger)


def record(session,worker,outcome,started):
    session.add(QueueAttempt(worker=worker,outcome=outcome,minute=int(time.time())//60,
        runtime_ms=max(0,int((time.monotonic()-started)*1000))))


def history(db,minutes=60,*,worker=None,outcome=None,end_minute=None,worker_limit=50):
    if type(worker_limit) is not int or not 1<=worker_limit<=100:
        raise ValueError('Worker summary limit must be 1 to 100')
    if type(minutes) is not int or not 1<=minutes<=1440:
        raise ValueError('History window must be 1 to 1440 minutes')
    if worker is not None:
        import re
        if not isinstance(worker,str) or not re.fullmatch(r"[a-f0-9]{32}",worker):raise ValueError("Invalid worker identity")
    if outcome is not None and outcome not in ("done","failed","retried"):raise ValueError("Invalid outcome")
    now=int(time.time())//60
    if end_minute is not None and (type(end_minute) is not int or not 0<=end_minute<=now):
        raise ValueError("Invalid history end minute")
    end=now if end_minute is None else end_minute
    start=max(0,end-minutes+1)
    valid=QueueAttempt.minute.between(start,end)
    if worker is not None:valid=valid & (QueueAttempt.worker==worker)
    if outcome is not None:valid=valid & (QueueAttempt.outcome==outcome)
    points={minute:{'minute':minute*60,'done':0,'failed':0,'retried':0,'runtime_ms':0}
            for minute in range(start,end+1)}
    with db.transaction() as session:
        rows=session.execute(select(QueueAttempt.minute,QueueAttempt.outcome,func.count(),
            func.sum(QueueAttempt.runtime_ms)).where(valid).group_by(QueueAttempt.minute,QueueAttempt.outcome))
        for minute,outcome,count,runtime in rows:
            if outcome not in ('done','failed','retried'):continue
            points[minute][outcome]=count
            points[minute]['runtime_ms']+=int(runtime)
        workers=session.execute(select(QueueAttempt.worker,func.count().label('attempts'),
            func.max(QueueAttempt.minute).label('latest')).where(valid).group_by(QueueAttempt.worker)
            .order_by(func.max(QueueAttempt.minute).desc(),QueueAttempt.worker).limit(worker_limit)).all()
    total=runtime=0
    for point in points.values():
        count=point['done']+point['failed']+point['retried']
        total+=count;runtime+=point['runtime_ms']
        point['average_runtime_ms']=round(point.pop('runtime_ms')/count,2) if count else None
    return {'enabled':True,'minutes':end-start+1,'attempts':total,
        'average_runtime_ms':round(runtime/total,2) if total else None,
        'points':list(points.values()),'workers':[{'id':row.worker,'attempts':row.attempts,
        'last_recorded_minute':row.latest*60} for row in workers]}


def prune(db,days=30):
    if type(days) is not int or not 1<=days<=365:
        raise ValueError('Retention must be 1 to 365 days')
    cutoff=int(time.time())//60-days*1440
    with db.transaction() as session:
        return session.execute(delete(QueueAttempt).where(QueueAttempt.minute<cutoff)).rowcount


def prune_batch(db,*,days=30,limit=500,worker=None,dry_run=False):
    """Delete one bounded batch of expired attempt telemetry."""
    if type(days) is not int or not 1<=days<=365 or type(limit) is not int or not 1<=limit<=500:
        raise ValueError("Invalid retention budget")
    if type(dry_run) is not bool:raise ValueError("Invalid preview policy")
    if worker is not None:
        import re
        if not isinstance(worker,str) or not re.fullmatch(r"[a-f0-9]{32}",worker):raise ValueError("Invalid worker identity")
    cutoff=int(time.time())//60-days*1440
    criteria=[QueueAttempt.minute<cutoff]
    if worker is not None:criteria.append(QueueAttempt.worker==worker)
    with db.transaction() as session:
        ids=list(session.scalars(select(QueueAttempt.id).where(*criteria).order_by(QueueAttempt.id).limit(limit+1)))
        if dry_run:return {"removed":0,"eligible":min(len(ids),limit),"more":len(ids)>limit}
        if not ids:return {"removed":0,"more":False}
        count=session.execute(delete(QueueAttempt).where(QueueAttempt.id.in_(ids[:limit]),*criteria)).rowcount
        return {"removed":count,"more":len(ids)>limit}
