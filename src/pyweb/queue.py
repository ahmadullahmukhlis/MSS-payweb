import time, json, secrets, re
from dataclasses import dataclass, field
from sqlalchemy import String, Text, Integer, select, update, func, or_, and_
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model
def _queue_mutation_count(session, statement):
    result=session.execute(statement)
    try:return result.rowcount
    finally:result.close()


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
    group_id:Mapped[str|None]=mapped_column(String(32),nullable=True,index=True)
    chain_step:Mapped[int|None]=mapped_column(Integer,nullable=True)
@dataclass(frozen=True)
class JobContext:
    """Cooperative renewal for an active job attempt; does not guarantee exactly-once work."""
    job_id: int
    attempt: int
    _queue: object = field(repr=False)
    _token: str = field(repr=False)

    def heartbeat(self):
        return self._queue._renew(self.job_id, self._token)


class Queue:
    """At-least-once delivery. Jobs must be idempotent; lease must exceed job duration."""
    def __init__(self,db,max_attempts=3,lease_seconds=300,*,history=False,supervision=False):
        if type(history) is not bool or type(supervision) is not bool: raise ValueError('Expected boolean queue settings')
        self.supervision_enabled=supervision; self._supervisor=None
        self.history_enabled=history; self.worker_id=secrets.token_hex(16)
        if type(max_attempts) is not int or type(lease_seconds) is not int or not 1<=max_attempts<=2**31-1 or not 1<=lease_seconds<=2**31-1: raise ValueError('Invalid queue settings')
        self.db=db; self.handlers={}; self.context_handlers=set(); self.max_attempts=max_attempts; self.lease_seconds=lease_seconds
    @staticmethod
    def _validate_registration(name,handler,with_context):
        if not isinstance(name,str) or not name.strip() or len(name)>200 or any(ord(c)<32 or ord(c)==127 for c in name) or not callable(handler) or type(with_context) is not bool:
            raise ValueError('Invalid job registration')

    def register(self,name,handler,*,with_context=False):
        self._validate_registration(name,handler,with_context)
        self.handlers[name]=handler
        if with_context: self.context_handlers.add(name)
        else: self.context_handlers.discard(name)
    def handler_catalog(self):
        """Snapshot local handler names and context requirements."""
        return {name:{"with_context":name in self.context_handlers} for name in self.handlers}

    def unregister(self,name):
        """Remove a handler from this worker without deleting queued jobs."""
        if not isinstance(name,str) or not name.strip() or len(name)>200 or any(ord(c)<32 or ord(c)==127 for c in name):
            raise ValueError("Invalid job name")
        if name not in self.handlers:return False
        del self.handlers[name]
        self.context_handlers.discard(name)
        return True

    def registered(self,name):
        return isinstance(name,str) and name in self.handlers

    def registered_names(self):
        return tuple(self.handlers)

    def context_names(self):
        return tuple(name for name in self.handlers if name in self.context_handlers)

    def plain_names(self):
        return tuple(name for name in self.handlers if name not in self.context_handlers)

    def register_if_missing(self,name,handler,*,with_context=False):
        self._validate_registration(name,handler,with_context)
        if self.registered(name): return False
        self.register(name,handler,with_context=with_context)
        return True

    def missing_handlers(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>500 or any(not isinstance(n,str) or not n.strip() or len(n)>200 or any(ord(c)<32 or ord(c)==127 for c in n) for n in names): raise ValueError('Invalid handler selection')
        return tuple(dict.fromkeys(n for n in names if not self.registered(n)))

    def unregister_many(self,names):
        if not isinstance(names,(tuple,list)) or len(names)>500 or any(not isinstance(n,str) or not n.strip() or len(n)>200 or any(ord(c)<32 or ord(c)==127 for c in n) for n in names) or len(set(names))!=len(names): raise ValueError('Invalid handler selection')
        return tuple(name for name in names if self.unregister(name))

    def job_exists(self,id):
        return self.status(id) is not None

    def job_state(self,id):
        row=self.status(id)
        return None if row is None else row['state']

    def job_attempts(self,id):
        row=self.status(id)
        return None if row is None else row['attempts']

    def _renew(self,id,token):
        with self.db.transaction() as s:
            now=int(time.time())
            result=s.execute(update(Job).where(Job.id==id,Job.state=='running',Job.lease_token==token,Job.lease_until>now).values(lease_until=now+self.lease_seconds))
            try:renewed=result.rowcount==1
            finally:result.close()
        if renewed and self._supervisor is not None: self._supervisor.touch(self.worker_id)
        return renewed
    def dispatch(self,name,payload=None,delay=0,*,session=None):
        if not isinstance(name,str) or name not in self.handlers: raise ValueError('Unknown job')
        if type(delay) is not int or not 0<=delay<=365*86400: raise ValueError('Invalid job delay')
        try:
            raw=json.dumps(payload,allow_nan=False,ensure_ascii=False)
            size=len(raw.encode("utf-8"))
        except (TypeError,ValueError,RecursionError) as exc: raise ValueError('Invalid job payload') from exc
        if size>1048576: raise ValueError('Job payload too large')
        def insert(s): return Job.create(s,name=name,payload=raw,available=int(time.time())+delay).id
        if session is not None: return insert(session)
        with self.db.transaction() as s: return insert(s)
    def dispatch_at(self,name,when,payload=None,*,session=None):
        """Schedule a job for an aware datetime using the existing delay budget."""
        from datetime import datetime
        import math
        if not isinstance(when,datetime) or when.utcoffset() is None:
            raise ValueError("Expected timezone-aware datetime")
        delay=max(0,math.ceil(when.timestamp()-int(time.time())))
        return self.dispatch(name,payload,delay,session=session)

    def _group(self,jobs,*,chain,session=None,on_success=None,on_failure=None,on_finally=None):
        from .queue_callbacks import add_callbacks
        handlers={'success':on_success,'failure':on_failure,'finally':on_finally}
        if any(name is not None and (not isinstance(name,str) or name not in self.handlers) for name in handlers.values()):
            raise ValueError('Unknown group callback job')
        items=[];total_bytes=0
        if isinstance(jobs,(str,bytes,dict)):raise ValueError("Invalid job group")
        try:inventory=iter(jobs)
        except TypeError:raise ValueError("Invalid job group") from None
        for item in inventory:
            if len(items)>=1000:raise ValueError('At most 1000 jobs per group')
            if not isinstance(item,(tuple,list)) or len(item)!=2:raise ValueError("Invalid group job")
            name,payload=item
            if not isinstance(name,str) or name not in self.handlers: raise ValueError('Unknown job')
            try:
                raw=json.dumps(payload,allow_nan=False,ensure_ascii=False)
                size=len(raw.encode("utf-8"))
            except (TypeError,ValueError,RecursionError) as exc: raise ValueError('Invalid job payload') from exc
            total_bytes+=size
            if size>1048576 or total_bytes>16777216:raise ValueError('Group payload budget exceeded')
            items.append((name,raw))
        if not items: raise ValueError('Empty job group')
        group=secrets.token_hex(16)
        def insert(s):
            now=int(time.time())
            for i,(name,payload) in enumerate(items):
                s.add(Job(name=name,payload=payload,available=now,group_id=group,
                          chain_step=i if chain else None,state='waiting' if chain and i else 'pending'))
            add_callbacks(s,group,handlers)
            s.flush()
            return group
        if session is not None: return insert(session)
        with self.db.transaction() as s: return insert(s)
    def batch(self,jobs,*,session=None,on_success=None,on_failure=None,on_finally=None):
        return self._group(jobs,chain=False,session=session,on_success=on_success,on_failure=on_failure,on_finally=on_finally)
    def chain(self,jobs,*,session=None,on_success=None,on_failure=None,on_finally=None):
        return self._group(jobs,chain=True,session=session,on_success=on_success,on_failure=on_failure,on_finally=on_finally)
    def group_callbacks(self,group):
        if not isinstance(group,str) or not re.fullmatch(r"[a-f0-9]{32}",group):
            raise ValueError("Invalid job group ID")
        from .queue_callbacks import status
        return status(self.db,group)
    def group_status(self,group):
        if not isinstance(group,str) or not re.fullmatch(r"[a-f0-9]{32}",group):
            raise ValueError("Invalid job group ID")
        from .queue_callbacks import members
        with self.db.transaction() as s:
            counts=dict(s.execute(select(Job.state,func.count()).where(Job.group_id==group,members()).group_by(Job.state)).all())
        if not counts: return None
        total=sum(counts.values())
        return {'id':group,'total':total,'counts':counts,'complete':counts.get('done',0)==total,
                'has_failures':bool(counts.get('failed',0)),
                'cancelled':counts.get('cancelled',0),
                'finished':not any(counts.get(state,0) for state in ('pending','waiting','running'))}
    def cancel_group(self,group):
        """Cancel unfinished jobs and invalidate active leases; does not interrupt Python handlers."""
        if not isinstance(group,str) or not re.fullmatch(r'[a-f0-9]{32}',group):
            raise ValueError('Invalid job group ID')
        from .queue_callbacks import members,lock_group,settle_locked
        with self.db.transaction() as s:
            lock_group(s,group)
            settle_locked(s,group)
            count=_queue_mutation_count(s, update(Job).where(Job.group_id==group,members(),
                Job.state.in_(('pending','waiting','running','failed'))).values(
                state='cancelled',error=None,lease_token=None,lease_until=None))
            settle_locked(s,group)
            return count
    def stats(self,*,name=None):
        if name is not None and (not isinstance(name,str) or name not in self.handlers):raise ValueError('Unknown job')
        stmt=select(Job.state,func.count()).group_by(Job.state)
        if name is not None:stmt=stmt.where(Job.name==name)
        with self.db.transaction() as s:return dict(s.execute(stmt).all())
    def ready_count(self,*,name=None):
        """Count pending registered jobs that are available for claiming."""
        if name is not None and (not isinstance(name,str) or name not in self.handlers):raise ValueError("Unknown job")
        names=tuple(self.handlers) if name is None else (name,)
        if not names:return 0
        stmt=select(func.count()).select_from(Job).where(Job.name.in_(names),Job.state=="pending",Job.available<=int(time.time()))
        with self.db.transaction() as s:return s.scalar(stmt)

    def delayed_count(self,*,name=None):
        """Count pending registered jobs scheduled for a future time."""
        if name is not None and (not isinstance(name,str) or name not in self.handlers):raise ValueError("Unknown job")
        names=tuple(self.handlers) if name is None else (name,)
        if not names:return 0
        stmt=select(func.count()).select_from(Job).where(Job.name.in_(names),Job.state=="pending",Job.available>int(time.time()))
        with self.db.transaction() as s:return s.scalar(stmt)

    def status_page(self,*,after=0,limit=100,state=None,name=None,group=None,standalone=False,grouped=False,registered_only=False,available_before=None,available_after=None,min_attempts=None):
        """Return a bounded metadata page in ascending job ID order."""
        if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500:
            raise ValueError("Invalid job page")
        if state is not None and (not isinstance(state,str) or state not in ("pending","waiting","running","done","failed","cancelled")):
            raise ValueError("Invalid job state")
        fields=(Job.id,Job.name,Job.state,Job.attempts,Job.available,Job.group_id,Job.chain_step)
        stmt=select(*fields).where(Job.id>after).order_by(Job.id).limit(limit+1)
        if state is not None:stmt=stmt.where(Job.state==state)
        if type(standalone) is not bool or (standalone and group is not None):raise ValueError("Invalid standalone filter")
        if standalone:stmt=stmt.where(Job.group_id.is_(None))
        if type(grouped) is not bool or (grouped and standalone):raise ValueError("Invalid grouped filter")
        if grouped:stmt=stmt.where(Job.group_id.is_not(None))
        if type(registered_only) is not bool:raise ValueError("Invalid registered filter")
        if registered_only:stmt=stmt.where(Job.name.in_(tuple(self.handlers)))
        for value in (available_before,available_after):
            if value is not None and (type(value) is not int or not 0<=value<2**63):raise ValueError("Invalid availability filter")
        if available_before is not None and available_after is not None and available_after>available_before:raise ValueError("Invalid availability range")
        if available_before is not None:stmt=stmt.where(Job.available<=available_before)
        if available_after is not None:stmt=stmt.where(Job.available>=available_after)
        if min_attempts is not None:
            if type(min_attempts) is not int or not 0<=min_attempts<2**31:raise ValueError("Invalid attempt filter")
            stmt=stmt.where(Job.attempts>=min_attempts)
        if group is not None:
            if not isinstance(group,str) or not re.fullmatch(r"[a-f0-9]{32}",group):raise ValueError("Invalid job group ID")
            stmt=stmt.where(Job.group_id==group)
        if name is not None:
            if not isinstance(name,str) or not name.strip() or len(name)>200 or any(ord(c)<32 or ord(c)==127 for c in name):raise ValueError("Invalid job name")
            stmt=stmt.where(Job.name==name)
        with self.db.transaction() as session:
            rows=[dict(row) for row in session.execute(stmt).mappings().all()]
        page=rows[:limit]
        return {"items":page,"next_cursor":page[-1]["id"] if len(rows)>limit else None}

    def status(self,id):
        """Return operational metadata for one job, excluding payload and secrets."""
        if type(id) is not int or not 1<=id<2**63:raise ValueError("Invalid job identity")
        fields=(Job.id,Job.name,Job.state,Job.attempts,Job.available,Job.group_id,Job.chain_step)
        with self.db.transaction() as session:
            row=session.execute(select(*fields).where(Job.id==id)).mappings().first()
            return None if row is None else dict(row)

    def status_many(self,ids):
        """Return metadata for selected job IDs without exposing payloads."""
        if not isinstance(ids,(tuple,list)) or len(ids)>500 or any(type(id) is not int or not 1<=id<2**63 for id in ids) or len(set(ids))!=len(ids):
            raise ValueError("Invalid job selection")
        if not ids:return {}
        fields=(Job.id,Job.name,Job.state,Job.attempts,Job.available,Job.group_id,Job.chain_step)
        with self.db.transaction() as session:
            result=session.execute(select(*fields).where(Job.id.in_(ids))).mappings()
            try:rows={row["id"]:dict(row) for row in result}
            finally:result.close()
        return {id:rows.get(id) for id in ids}

    def cancel(self,id):
        """Cancel an unclaimed standalone job without interfering with group callbacks."""
        if type(id) is not int or not 1<=id<2**63:raise ValueError('Invalid job identity')
        with self.db.transaction() as s:
            return _queue_mutation_count(s, update(Job).where(Job.id==id,Job.state=='pending',Job.group_id.is_(None))
                .values(state='cancelled',error=None,lease_token=None,lease_until=None))==1

    def cancel_many(self,ids):
        """Cancel selected unclaimed standalone jobs in one transaction."""
        if not isinstance(ids,(tuple,list)) or len(ids)>500 or any(type(id) is not int or not 1<=id<2**63 for id in ids) or len(set(ids))!=len(ids):
            raise ValueError("Invalid job selection")
        if not ids:return 0
        with self.db.transaction() as session:
            return _queue_mutation_count(session, update(Job).where(Job.id.in_(ids),Job.state=="pending",Job.group_id.is_(None)).values(
                state="cancelled",error=None,lease_token=None,lease_until=None))

    def state_count(self,state,*,name=None):
        if state not in ("pending","waiting","running","done","failed","cancelled"):raise ValueError("Invalid job state")
        if name is not None and (not isinstance(name,str) or not name.strip() or len(name)>200):raise ValueError("Invalid job name")
        stmt=select(func.count()).select_from(Job).where(Job.state==state)
        if name is not None:stmt=stmt.where(Job.name==name)
        with self.db.transaction() as s:return s.scalar(stmt)

    def next_available(self,*,name=None):
        if name is not None and name not in self.handlers:raise ValueError("Unknown job")
        names=tuple(self.handlers) if name is None else (name,)
        if not names:return None
        with self.db.transaction() as s:
            return s.scalar(select(func.min(Job.available)).where(Job.state=="pending",Job.name.in_(names)))

    def retry_many_standalone(self,ids):
        ids=self._administrative_ids(ids)
        if not ids:return 0
        with self.db.transaction() as s:
            return _queue_mutation_count(s, update(Job).where(Job.id.in_(ids),Job.state=="failed",Job.group_id.is_(None)).values(state="pending",attempts=0,error=None,available=int(time.time()),lease_token=None,lease_until=None))

    def _administrative_ids(self,ids):
        if not isinstance(ids,(list,tuple)) or len(ids)>500 or any(type(id) is not int or not 1<=id<2**63 for id in ids) or len(set(ids))!=len(ids):raise ValueError("Invalid job selection")
        return tuple(ids)

    def delete_finished(self,ids):
        """Delete only completed or cancelled standalone jobs; preserve group history."""
        from sqlalchemy import delete
        ids=self._administrative_ids(ids)
        if not ids:return 0
        with self.db.transaction() as s:
            return _queue_mutation_count(s, delete(Job).where(Job.id.in_(ids),Job.state.in_(("done","cancelled")),Job.group_id.is_(None)))

    def expired_lease_count(self):
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(Job).where(Job.state=="running",Job.lease_until<=int(time.time())))

    def reschedule(self,id,delay):
        """Reschedule an unclaimed standalone job without resetting its attempts."""
        if type(id) is not int or not 1<=id<2**63:raise ValueError("Invalid job identity")
        if type(delay) is not int or not 0<=delay<=365*86400:raise ValueError("Invalid job delay")
        with self.db.transaction() as s:
            return _queue_mutation_count(s, update(Job).where(Job.id==id,Job.state=="pending",Job.group_id.is_(None))
                .values(available=int(time.time())+delay))==1

    def reschedule_many(self,ids,delay):
        """Reschedule selected unclaimed standalone jobs in one update."""
        if not isinstance(ids,(tuple,list)) or len(ids)>500 or any(type(id) is not int or not 1<=id<2**63 for id in ids) or len(set(ids))!=len(ids):
            raise ValueError("Invalid job selection")
        if type(delay) is not int or not 0<=delay<=365*86400:raise ValueError("Invalid job delay")
        if not ids:return 0
        with self.db.transaction() as session:
            return _queue_mutation_count(session, update(Job).where(Job.id.in_(ids),Job.state=="pending",Job.group_id.is_(None)).values(
                available=int(time.time())+delay))

    def reschedule_at(self,id,when):
        """Move an unclaimed standalone job to an aware datetime."""
        from datetime import datetime
        import math
        if not isinstance(when,datetime) or when.utcoffset() is None:
            raise ValueError("Expected timezone-aware datetime")
        delay=max(0,math.ceil(when.timestamp()-int(time.time())))
        return self.reschedule(id,delay)

    def retry(self,id):
        if type(id) is not int or not 1<=id<2**63:raise ValueError('Invalid job identity')
        from .queue_callbacks import lock_group,settle_locked
        with self.db.transaction() as s:
            row=s.execute(select(Job.group_id,Job.chain_step).where(Job.id==id,Job.state=='failed')).first()
        if row is None: return False
        group,step=row
        with self.db.transaction() as s:
            if group is not None and (step is None or step>=0):
                lock_group(s,group)
                settle_locked(s,group)
            return _queue_mutation_count(s, update(Job).where(Job.id==id,Job.state=='failed').values(state='pending',attempts=0,error=None,available=int(time.time()),lease_token=None,lease_until=None))==1
    def count_by_handler(self,*,limit=100):
        if type(limit) is not int or not 1<=limit<=500: raise ValueError('Invalid report limit')
        with self.db.transaction() as s: return dict(s.execute(select(Job.name,func.count()).group_by(Job.name).order_by(Job.name).limit(limit)).all())

    def count_by_state(self,*,name=None):
        stmt=select(Job.state,func.count()).group_by(Job.state)
        if name is not None: stmt=stmt.where(Job.name==name)
        with self.db.transaction() as s: return dict(s.execute(stmt).all())

    def unregistered_job_count(self):
        with self.db.transaction() as s: return s.scalar(select(func.count()).select_from(Job).where(Job.name.not_in(tuple(self.handlers))))

    def grouped_job_count(self):
        with self.db.transaction() as s: return s.scalar(select(func.count()).select_from(Job).where(Job.group_id.is_not(None)))

    def standalone_job_count(self):
        with self.db.transaction() as s: return s.scalar(select(func.count()).select_from(Job).where(Job.group_id.is_(None)))

    def job_available_at(self,id):
        row=self.status(id)
        return None if row is None else row['available']

    def failed_ids(self,*,after=0,limit=100):
        return tuple(row['id'] for row in self.status_page(after=after,limit=limit,state='failed')['items'])

    def pending_ids(self,*,after=0,limit=100):
        return tuple(row['id'] for row in self.status_page(after=after,limit=limit,state='pending')['items'])

    def attempt_histogram(self,*,name=None,limit=100):
        if type(limit) is not int or not 1<=limit<=500: raise ValueError('Invalid report limit')
        stmt=select(Job.attempts,func.count()).group_by(Job.attempts).order_by(Job.attempts).limit(limit)
        if name is not None: stmt=stmt.where(Job.name==name)
        with self.db.transaction() as s: return dict(s.execute(stmt).all())

    def dispatch_if(self,condition,name,payload=None,delay=0,*,session=None):
        if type(condition) is not bool: raise TypeError('Expected boolean condition')
        return self.dispatch(name,payload,delay,session=session) if condition else None


    def handler_count(self):
        return len(self.handlers)

    def handlers_under(self, prefix):
        if not isinstance(prefix, str) or not prefix:
            raise ValueError("Invalid handler prefix")
        return tuple(name for name in self.handlers if name.startswith(prefix))

    def require_handlers(self, names):
        missing = self.missing_handlers(names)
        if missing:
            raise LookupError("Missing queue handlers: " + ", ".join(missing))
        return self

    def terminal_count(self):
        stmt = select(func.count()).select_from(Job).where(Job.state.in_(("done", "failed", "cancelled")))
        with self.db.transaction() as session:
            return session.scalar(stmt)

    def nonterminal_count(self):
        stmt = select(func.count()).select_from(Job).where(Job.state.in_(("pending", "waiting", "running")))
        with self.db.transaction() as session:
            return session.scalar(stmt)

    def ready_handlers(self, *, now=None):
        now = int(time.time()) if now is None else now
        if type(now) is not int or not 0 <= now < 2**63:
            raise ValueError("Invalid clock")
        names=tuple(self.handlers)
        if not names:return ()
        stmt = select(Job.name).where(Job.state == "pending", Job.available <= now, Job.name.in_(names)).distinct().order_by(Job.name)
        with self.db.transaction() as session:
            rows=session.scalars(stmt)
            try:return tuple(rows)
            finally:rows.close()

    def oldest_pending_available(self, *, registered_only=True):
        if type(registered_only) is not bool:
            raise ValueError("Invalid handler policy")
        stmt = select(func.min(Job.available)).where(Job.state == "pending")
        if registered_only:
            stmt = stmt.where(Job.name.in_(tuple(self.handlers)))
        with self.db.transaction() as session:
            return session.scalar(stmt)

    def pending_age(self, *, now=None, registered_only=True):
        now = int(time.time()) if now is None else now
        if type(now) is not int or not 0 <= now < 2**63:
            raise ValueError("Invalid clock")
        available = self.oldest_pending_available(registered_only=registered_only)
        return None if available is None else max(0, now - available)

    def attempt_range(self, *, state=None):
        if state is not None and state not in ("pending", "waiting", "running", "done", "failed", "cancelled"):
            raise ValueError("Invalid job state")
        stmt = select(func.min(Job.attempts), func.max(Job.attempts))
        if state is not None:
            stmt = stmt.where(Job.state == state)
        with self.db.transaction() as session:
            return tuple(session.execute(stmt).one())

    def status_page_before(self, *, before, limit=100, state=None):
        if type(before) is not int or not 1 <= before < 2**63 or type(limit) is not int or not 1 <= limit <= 500:
            raise ValueError("Invalid reverse page")
        if state is not None and state not in ("pending", "waiting", "running", "done", "failed", "cancelled"):
            raise ValueError("Invalid job state")
        fields = (Job.id, Job.name, Job.state, Job.attempts, Job.available, Job.group_id, Job.chain_step)
        stmt = select(*fields).where(Job.id < before).order_by(Job.id.desc()).limit(limit + 1)
        if state is not None:
            stmt = stmt.where(Job.state == state)
        with self.db.transaction() as session:
            rows = [dict(row) for row in session.execute(stmt).mappings()]
        page = rows[:limit]
        return {"items": page, "next_cursor": page[-1]["id"] if len(rows) > limit else None}


    def dispatch_many(self,jobs,*,session=None,maximum=100):
        if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(jobs,(tuple,list)) or not 1<=len(jobs)<=maximum:
            raise ValueError("Invalid job batch")
        prepared=[]
        total=0
        for item in jobs:
            if not isinstance(item,(tuple,list)) or len(item)!=3:
                raise ValueError("Expected name, payload and delay")
            name,payload,delay=item
            if not self.registered(name) or type(delay) is not int or not 0<=delay<=365*86400:
                raise ValueError("Invalid job specification")
            try:
                raw=json.dumps(payload,allow_nan=False,ensure_ascii=False)
                size=len(raw.encode("utf-8"))
            except (TypeError,ValueError,RecursionError) as exc:
                raise ValueError("Invalid job payload") from exc
            total+=size
            if size>1048576 or total>16777216:
                raise ValueError("Job batch exceeds byte budget")
            prepared.append((name,raw,delay))
        def insert(s):
            now=int(time.time())
            return tuple(Job.create(s,name=name,payload=raw,available=now+delay).id for name,raw,delay in prepared)
        if session is not None:
            return insert(session)
        with self.db.transaction() as s:
            return insert(s)

    def dispatch_each(self,name,payloads,*,delay=0,session=None,maximum=100):
        if not isinstance(payloads,(list,tuple)) or type(maximum) is not int or not 1<=maximum<=1000 or not 1<=len(payloads)<=maximum:
            raise ValueError("Invalid payload batch")
        return self.dispatch_many([(name,p,delay) for p in payloads],session=session,maximum=maximum)

    def dispatch_many_at(self,jobs,*,session=None,maximum=100):
        from datetime import datetime
        import math
        if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(jobs,(list,tuple)) or not 1<=len(jobs)<=maximum:
            raise ValueError("Invalid scheduled batch")
        now=int(time.time())
        prepared=[]
        for item in jobs:
            if not isinstance(item,(tuple,list)) or len(item)!=3:
                raise ValueError("Invalid scheduled job")
            name,payload,when=item
            if not isinstance(when,datetime) or when.utcoffset() is None:
                raise ValueError("Expected timezone-aware datetime")
            prepared.append((name,payload,max(0,math.ceil(when.timestamp()-now))))
        return self.dispatch_many(prepared,session=session,maximum=maximum)

    def registered_job_count(self):
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(Job).where(Job.name.in_(tuple(self.handlers))))

    def state_counts_for(self,names):
        if not isinstance(names,(tuple,list)) or len(names)>100 or any(not isinstance(n,str) or not n or len(n)>200 for n in names) or len(set(names))!=len(names):
            raise ValueError("Invalid handler selection")
        names=tuple(names)
        result={n:{} for n in names}
        if not names:return result
        with self.db.transaction() as s:
            rows=s.execute(select(Job.name,Job.state,func.count()).where(Job.name.in_(names)).group_by(Job.name,Job.state))
            try:
                for name,state,count in rows:
                    result[name][state]=count
            finally:rows.close()
        return result

    def ready_ids(self,*,after=0,limit=100,now=None):
        if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500:
            raise ValueError("Invalid page")
        now=int(time.time()) if now is None else now
        if type(now) is not int or not 0<=now<2**63:
            raise ValueError("Invalid clock")
        names=tuple(self.handlers)
        if not names:return ()
        with self.db.transaction() as s:
            result=s.scalars(select(Job.id).where(Job.id>after,Job.state=="pending",Job.available<=now,Job.name.in_(names)).order_by(Job.id).limit(limit))
            try:return tuple(result)
            finally:result.close()

    def delayed_ids(self,*,after=0,limit=100,now=None):
        if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500:
            raise ValueError("Invalid page")
        now=int(time.time()) if now is None else now
        if type(now) is not int or not 0<=now<2**63:
            raise ValueError("Invalid clock")
        with self.db.transaction() as s:
            return tuple(s.scalars(select(Job.id).where(Job.id>after,Job.state=="pending",Job.available>now).order_by(Job.id).limit(limit)))

    def terminal_ids(self,*,after=0,limit=100):
        if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500:
            raise ValueError("Invalid page")
        with self.db.transaction() as s:
            return tuple(s.scalars(select(Job.id).where(Job.id>after,Job.state.in_(("done","failed","cancelled"))).order_by(Job.id).limit(limit)))

    def missing_job_ids(self,ids):
        return tuple(i for i,row in self.status_many(ids).items() if row is None)

    def require_job_statuses(self,ids):
        rows=self.status_many(ids)
        if any(row is None for row in rows.values()):
            raise LookupError("Missing jobs")
        return rows

    def once(self):
        from .queue_callbacks import reconcile
        reconcile(self.db)
        now=int(time.time()); token=secrets.token_hex(32)
        names=tuple(self.handlers)
        if not names:return False
        eligible=and_(Job.name.in_(names),or_(and_(Job.state=='pending',Job.available<=now),and_(Job.state=='running',Job.lease_until<=now)))
        with self.db.transaction() as s:
            result=s.execute(update(Job).where(eligible,Job.attempts>=self.max_attempts).values(state='failed',error='AttemptLimit',lease_until=None,lease_token=None))
            result.close()
            job=s.scalars(select(Job).where(eligible,Job.attempts<self.max_attempts).order_by(Job.id).limit(1)).first()
            if job:
                id,name,payload,attempts=job.id,job.name,job.payload,job.attempts+1
                group,step=job.group_id,job.chain_step
                result=s.execute(update(Job).where(Job.id==id,eligible,Job.attempts<self.max_attempts).values(state='running',attempts=Job.attempts+1,lease_until=now+self.lease_seconds,lease_token=token))
                try:changed=result.rowcount
                finally:result.close()
            else: changed=0
        if not changed: return bool(reconcile(self.db))
        started=time.monotonic()
        try:
            data=json.loads(payload)
            from .orm_tools import sync_call
            if name in self.context_handlers: sync_call(self.handlers[name],data,JobContext(id,attempts,self,token))
            else: sync_call(self.handlers[name],data)
        except Exception as exc:
            values=dict(state='failed' if attempts>=self.max_attempts else 'pending',available=int(time.time())+min(60,2**min(attempts,6)),error=type(exc).__name__)
        else: values=dict(state='done',error=None)
        with self.db.transaction() as s:
            result=s.execute(update(Job).where(Job.id==id,Job.lease_token==token,Job.state=='running',Job.lease_until>int(time.time())).values(**values,lease_token=None,lease_until=None))
            try:changed=result.rowcount
            finally:result.close()
            if changed and self.history_enabled:
                from .queue_history import record
                record(s,self.worker_id,'retried' if values['state']=='pending' else values['state'],started)
            if changed and values['state']=='done' and group is not None and step is not None and step>=0:
                s.execute(update(Job).where(Job.group_id==group,Job.chain_step==step+1,Job.state=='waiting').values(state='pending',available=int(time.time())))
        return True
    def work(self):
        if self.supervision_enabled:
            from .queue_supervision import SupervisedWorker
            with SupervisedWorker(self) as worker:
                while True:
                    if not worker.tick(): time.sleep(1)
        while True:
            if not self.once(): time.sleep(1)
