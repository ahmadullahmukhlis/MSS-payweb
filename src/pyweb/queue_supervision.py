"""Cooperative SQL-backed worker supervision, independent of job leases."""
import re
import time
from sqlalchemy import Boolean, BigInteger, String, select, update, delete, or_, and_, case, func
from sqlalchemy.orm import Mapped, mapped_column
from .database import Model


class Worker(Model):
    __tablename__ = 'pyweb_queue_workers'
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    state: Mapped[str] = mapped_column(String(16))
    paused: Mapped[bool] = mapped_column(Boolean, default=False)
    started: Mapped[int] = mapped_column(BigInteger)
    seen: Mapped[int] = mapped_column(BigInteger)
    expires: Mapped[int] = mapped_column(BigInteger, index=True)


def _id(value):
    if not isinstance(value, str) or not re.fullmatch(r'[a-f0-9]{32}', value):
        raise ValueError('Invalid worker ID')
    return value


def _worker_mutation_count(session, statement):
    result=session.execute(statement)
    try:return result.rowcount
    finally:result.close()


class WorkerRegistry:
    def __init__(self, db, ttl=30):
        if type(ttl) is not int or not 5 <= ttl <= 3600:
            raise ValueError('Worker heartbeat TTL must be 5 to 3600 seconds')
        self.db, self.ttl = db, ttl

    def start(self, worker):
        now = int(time.time())
        with self.db.transaction() as s:
            s.add(Worker(id=_id(worker), state='idle', paused=False,
                         started=now, seen=now, expires=now+self.ttl))

    def poll(self, worker):
        """Read the desired pause flag at an atomic polling boundary."""
        now = int(time.time())
        with self.db.transaction() as s:
            changed = _worker_mutation_count(s, update(Worker).where(Worker.id==_id(worker), Worker.state!='stopped').values(
                state=case((Worker.paused.is_(True), 'paused'), else_='busy'), seen=now, expires=now+self.ttl))
            if changed != 1:
                raise RuntimeError('Worker registration unavailable')
            return not s.scalar(select(Worker.paused).where(Worker.id==worker))

    def touch(self, worker, state='busy'):
        if state not in ('busy','idle'):
            raise ValueError('Invalid worker state')
        now = int(time.time())
        with self.db.transaction() as s:
            changed = _worker_mutation_count(s, update(Worker).where(Worker.id==_id(worker), Worker.state!='stopped').values(
                state=state, seen=now, expires=now+self.ttl))
            if changed != 1:
                raise RuntimeError('Worker registration unavailable')

    def stop(self, worker):
        now = int(time.time())
        with self.db.transaction() as s:
            return _worker_mutation_count(s, update(Worker).where(Worker.id==_id(worker), Worker.state!='stopped').values(
                state='stopped', seen=now, expires=now)) == 1

    def pause(self, worker, paused=True):
        if type(paused) is not bool:
            raise ValueError('Invalid pause flag')
        with self.db.transaction() as s:
            # Desired state is independent of the current in-flight job.
            return _worker_mutation_count(s, update(Worker).where(Worker.id==_id(worker), Worker.state!='stopped').values(paused=paused)) == 1

    def listing(self, limit=100):
        if type(limit) is not int or not 1<=limit<=100:
            raise ValueError('Invalid worker limit')
        now = int(time.time())
        with self.db.transaction() as s:
            result=s.scalars(select(Worker).order_by(Worker.seen.desc(),Worker.id).limit(limit))
            try:rows=result.all()
            finally:result.close()
            return [{'id':r.id, 'state':'stale' if r.state!='stopped' and r.expires<=now else r.state,
                     'pause_requested':r.paused, 'started':r.started, 'last_seen':r.seen,
                     'expires':r.expires} for r in rows]

    def summary(self):
        """Aggregate all workers, independent of the operator listing page size."""
        now = int(time.time())
        state = case((and_(Worker.state != 'stopped', Worker.expires <= now), 'stale'),
                     else_=Worker.state)
        with self.db.transaction() as s:
            rows = s.execute(select(state.label('state'), func.count())
                             .group_by(state)).all()
        counts = {name: 0 for name in ('idle', 'busy', 'paused', 'stale', 'stopped')}
        counts.update(dict(rows))
        return {'total': sum(counts.values()), 'states': counts,
                'active': counts['idle'] + counts['busy'] + counts['paused']}

    def prune(self, days=7):
        if type(days) is not int or not 1<=days<=365:
            raise ValueError('Worker retention must be 1 to 365 days')
        cutoff=int(time.time())-days*86400
        with self.db.transaction() as s:
            return _worker_mutation_count(s, delete(Worker).where(Worker.expires<cutoff))


    def get(self,worker):
        now=int(time.time())
        with self.db.transaction() as s:
            row=s.get(Worker,_id(worker))
            if row is None: return None
            return {'id':row.id,'state':'stale' if row.state!='stopped' and row.expires<=now else row.state,'pause_requested':row.paused,'last_seen':row.seen,'started':row.started,'expires':row.expires}

    def exists(self,worker):
        return self.get(worker) is not None

    def active(self,worker):
        row=self.get(worker)
        return row is not None and row['state'] in ('idle','busy','paused')

    def pause_many(self,workers,paused=True):
        if not isinstance(workers,(tuple,list)) or not 1<=len(workers)<=100 or type(paused) is not bool: raise ValueError('Invalid worker selection')
        ids=tuple(map(_id,workers))
        if len(set(ids))!=len(ids): raise ValueError('Duplicate worker')
        with self.db.transaction() as s: return _worker_mutation_count(s, update(Worker).where(Worker.id.in_(ids),Worker.state!='stopped').values(paused=paused))

    def resume(self,worker):
        return self.pause(worker,False)

    def requested_pause_count(self):
        with self.db.transaction() as s: return s.scalar(select(func.count()).select_from(Worker).where(Worker.paused.is_(True),Worker.state!='stopped',Worker.expires>int(time.time())))

    def state_count(self,state):
        if state not in ('idle','busy','paused','stale','stopped'): raise ValueError('Unknown worker state')
        return self.summary()['states'][state]

    def page(self,*,after=None,limit=100,state=None,pause_requested=None,seen_after=None):
        if type(limit) is not int or not 1<=limit<=100: raise ValueError('Invalid page size')
        if state is not None and state not in ('idle','busy','paused','stale','stopped'):raise ValueError('Invalid worker state')
        if pause_requested is not None and type(pause_requested) is not bool:raise ValueError('Invalid pause selection')
        if seen_after is not None and (type(seen_after) is not int or not 0<=seen_after<2**63):raise ValueError('Invalid heartbeat boundary')
        now=int(time.time())
        stmt=select(Worker).order_by(Worker.id).limit(limit+1)
        if state is not None:
            effective=case((and_(Worker.state!='stopped',Worker.expires<=now),'stale'),else_=Worker.state)
            stmt=stmt.where(effective==state)
        if pause_requested is not None:stmt=stmt.where(Worker.paused.is_(pause_requested))
        if seen_after is not None:stmt=stmt.where(Worker.seen>=seen_after)
        if after is not None: stmt=stmt.where(Worker.id>_id(after))
        with self.db.transaction() as s:
            rows=list(s.scalars(stmt));data=[{'id':r.id,'state':'stale' if r.state!='stopped' and r.expires<=now else r.state,'pause_requested':r.paused,'last_seen':r.seen} for r in rows[:limit]]
        return {'data':data,'next_after':data[-1]['id'] if len(rows)>limit else None}

    def stale_ids(self,*,limit=100):
        if type(limit) is not int or not 1<=limit<=100: raise ValueError('Invalid limit')
        with self.db.transaction() as s: return tuple(s.scalars(select(Worker.id).where(Worker.state!='stopped',Worker.expires<=int(time.time())).order_by(Worker.id).limit(limit)))

    def prune_stopped(self,*,days=7,limit=100):
        if type(days) is not int or not 1<=days<=365 or type(limit) is not int or not 1<=limit<=1000: raise ValueError('Invalid retention')
        cutoff=int(time.time())-days*86400
        with self.db.transaction() as s:
            ids=select(Worker.id).where(Worker.state=='stopped',Worker.expires<cutoff).order_by(Worker.id).limit(limit)
            return _worker_mutation_count(s, delete(Worker).where(Worker.id.in_(ids),Worker.state=='stopped',Worker.expires<cutoff))

    def status_many(self,workers):
        if not isinstance(workers,(tuple,list)) or len(workers)>100: raise ValueError('Invalid workers')
        ids=tuple(map(_id,workers))
        if len(set(ids))!=len(ids): raise ValueError('Duplicate workers')
        if not ids:return {}
        now=int(time.time())
        with self.db.transaction() as s:
            result=s.scalars(select(Worker).where(Worker.id.in_(ids)))
            try:rows={r.id:{'id':r.id,'state':'stale' if r.state!='stopped' and r.expires<=now else r.state,'pause_requested':r.paused,'last_seen':r.seen,'started':r.started,'expires':r.expires} for r in result}
            finally:result.close()
        return {k:rows.get(k) for k in ids}

    def missing_workers(self,workers):
        return tuple(k for k,v in self.status_many(workers).items() if v is None)

    def require_workers(self,workers):
        rows=self.status_many(workers)
        if any(v is None for v in rows.values()): raise LookupError('Unknown worker')
        return rows

    def active_ids(self,*,limit=100):
        if type(limit) is not int or not 1<=limit<=100: raise ValueError('Invalid limit')
        with self.db.transaction() as s:
            return tuple(s.scalars(select(Worker.id).where(Worker.state!='stopped',Worker.expires>int(time.time())).order_by(Worker.id).limit(limit)))

    def paused_ids(self,*,limit=100):
        if type(limit) is not int or not 1<=limit<=100: raise ValueError('Invalid limit')
        with self.db.transaction() as s:
            return tuple(s.scalars(select(Worker.id).where(Worker.state!='stopped',Worker.expires>int(time.time()),Worker.paused.is_(True)).order_by(Worker.id).limit(limit)))

    def resume_many(self,workers):
        return self.pause_many(workers,False)

    def stop_many(self,workers):
        if not isinstance(workers,(list,tuple)) or not 1<=len(workers)<=100: raise ValueError('Invalid workers')
        ids=tuple(map(_id,workers))
        if len(set(ids))!=len(ids): raise ValueError('Duplicate workers')
        now=int(time.time())
        with self.db.transaction() as s:
            return _worker_mutation_count(s, update(Worker).where(Worker.id.in_(ids),Worker.state!='stopped').values(state='stopped',seen=now,expires=now))

    def heartbeat_age(self,worker):
        row=self.get(worker)
        return None if row is None else max(0,int(time.time())-row['last_seen'])

    def expires_in(self,worker):
        row=self.get(worker)
        return None if row is None else max(0,row['expires']-int(time.time()))

    def capacity_report(self):
        report=self.summary()
        return {**report,'available':report['states']['idle'],'unavailable':report['states']['stale']+report['states']['stopped']}


class SupervisedWorker:
    """One worker registration per run; pauses never interrupt a handler."""
    def __init__(self, queue, ttl=30):
        self.queue=queue
        self.registry=WorkerRegistry(queue.db,ttl)

    def __enter__(self):
        import secrets
        if self.queue._supervisor is not None:
            raise RuntimeError('Queue already supervised')
        self.queue.worker_id=secrets.token_hex(16)
        self.registry.start(self.queue.worker_id)
        self.queue._supervisor=self.registry
        return self

    def __exit__(self,*exc):
        self.queue._supervisor=None
        self.registry.stop(self.queue.worker_id)

    def tick(self):
        if self.queue._supervisor is not self.registry:
            raise RuntimeError('Worker must be entered first')
        if not self.registry.poll(self.queue.worker_id):
            return False
        try:
            return self.queue.once()
        finally:
            self.registry.touch(self.queue.worker_id,'idle')
