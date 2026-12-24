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
                from .orm_tools import sync_call
                result=sync_call(callback)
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

    def recent_by_state(self,name,state,limit=50):
        if state not in ("running","completed","failed"):raise ValueError("Invalid history selection")
        return self.recent(name,limit=limit,state=state)

    def latest(self,name):
        return next(iter(self.recent(name,limit=1)),None)

    def state_counts(self,name,limit=50):
        from collections import Counter
        return dict(Counter(row["state"] for row in self.recent(name,limit=limit)))

    def durations(self,name,limit=50):
        return tuple(row["finished"]-row["started"] for row in self.recent(name,limit=limit) if row["finished"] is not None and row["finished"]>=row["started"])

    def success_ratio(self,name,limit=50):
        counts=self.state_counts(name,limit)
        completed=counts.get("completed",0);terminal=completed+counts.get("failed",0)
        return completed/terminal if terminal else None

    def stale_running(self,name,*,age_seconds,limit=50):
        if type(age_seconds) is not int or age_seconds<0:raise ValueError("Invalid age")
        self._name(name)
        if type(limit) is not int or not 1<=limit<=200:
            raise ValueError("Invalid history selection")
        cutoff=self._now()-age_seconds
        if cutoff<0:
            return ()
        stmt=select(ScheduleExecution).where(
            ScheduleExecution.name==name,ScheduleExecution.state=="running",
            ScheduleExecution.started<=cutoff
        ).order_by(ScheduleExecution.started.desc(),ScheduleExecution.id).limit(limit)
        with self.db.transaction() as session:
            return tuple({"id":row.id,"state":row.state,"started":row.started,"finished":row.finished}
                         for row in session.scalars(stmt))

    def recent_failures(self,name,limit=50):
        return self.recent_by_state(name,"failed",limit=limit)

    def history_report(self,name,limit=50):
        from collections import Counter
        rows=self.recent(name,limit=limit)
        durations=[r["finished"]-r["started"] for r in rows if r["finished"] is not None and r["finished"]>=r["started"]]
        return {"count":len(rows),"states":dict(Counter(r["state"] for r in rows)),"mean_duration":sum(durations)/len(durations) if durations else None,"possibly_truncated":len(rows)==limit}

    def last_completed(self,name):
        return next(iter(self.recent_by_state(name,"completed",limit=1)),None)

    def history_names(self,*,limit=100):
        if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid name limit")
        with self.db.transaction() as s:
            return tuple(s.scalars(select(ScheduleExecution.name).distinct().order_by(ScheduleExecution.name).limit(limit)))


def history_window(history,name,*,start,end,limit=200,state=None):
    history._name(name)
    if any(type(v) is not int for v in (start,end,limit)) or not 0<=start<=end<2**63 or not 1<=limit<=1000 or state not in (None,'running','completed','failed'):raise ValueError('Invalid history window')
    stmt=select(ScheduleExecution).where(ScheduleExecution.name==name,ScheduleExecution.started>=start,ScheduleExecution.started<end)
    if state is not None:stmt=stmt.where(ScheduleExecution.state==state)
    with history.db.transaction() as s:
        rows=list(s.scalars(stmt.order_by(ScheduleExecution.started,ScheduleExecution.id).limit(limit+1)))
        if len(rows)>limit:raise ValueError('History window exceeds budget')
        return tuple({'id':r.id,'state':r.state,'started':r.started,'finished':r.finished} for r in rows)


def history_window_counts(history,name,**options):
    from collections import Counter
    return dict(Counter(r['state'] for r in history_window(history,name,**options)))


def history_window_durations(history,name,**options):
    return tuple(r['finished']-r['started'] for r in history_window(history,name,**options) if r['finished'] is not None and r['finished']>=r['started'])


def history_window_success_ratio(history,name,**options):
    counts=history_window_counts(history,name,**options);n=counts.get('completed',0)+counts.get('failed',0)
    return counts.get('completed',0)/n if n else None


def history_window_report(history,name,**options):
    from collections import Counter
    rows=history_window(history,name,**options);durations=[r['finished']-r['started'] for r in rows if r['finished'] is not None and r['finished']>=r['started']]
    return {'count':len(rows),'states':dict(Counter(r['state'] for r in rows)),'min_duration':min(durations,default=None),'max_duration':max(durations,default=None),'mean_duration':sum(durations)/len(durations) if durations else None}


def history_window_slow_runs(history,name,*,minimum_seconds,**options):
    if type(minimum_seconds) is not int or minimum_seconds<0:raise ValueError('Invalid duration')
    return tuple(r for r in history_window(history,name,**options) if r['finished'] is not None and r['finished']-r['started']>=minimum_seconds)


def history_window_failure_ids(history,name,**options):
    return tuple(r['id'] for r in history_window(history,name,**options) if r['state']=='failed')


def history_window_running_ids(history,name,**options):
    return tuple(r['id'] for r in history_window(history,name,**options) if r['state']=='running')


def history_window_last(history,name,**options):
    rows=history_window(history,name,**options)
    return rows[-1] if rows else None


def history_window_require_success(history,name,*,minimum_ratio=1.0,**options):
    if type(minimum_ratio) not in (int,float) or not 0<=minimum_ratio<=1:raise ValueError('Invalid ratio')
    ratio=history_window_success_ratio(history,name,**options)
    if ratio is None or ratio<minimum_ratio:raise RuntimeError('Schedule success threshold not met')
    return ratio

def history_window_count(history,name,**options):
    return len(history_window(history,name,**options))

def history_window_completed_ids(history,name,**options):
    return tuple(r['id'] for r in history_window(history,name,**options) if r['state']=='completed')

def history_window_terminal_count(history,name,**options):
    return sum(r['state'] in ('completed','failed') for r in history_window(history,name,**options))

def history_window_first(history,name,**options):
    return next(iter(history_window(history,name,**options)),None)

def history_window_median(history,name,**options):
    from statistics import median
    values=history_window_durations(history,name,**options)
    return median(values) if values else None

def history_window_total_duration(history,name,**options):
    return sum(history_window_durations(history,name,**options))

def history_window_failure_ratio(history,name,**options):
    from fractions import Fraction
    counts=history_window_counts(history,name,**options);total=counts.get('completed',0)+counts.get('failed',0)
    return Fraction(counts.get('failed',0),total) if total else None

def history_window_require_terminal(history,name,**options):
    rows=history_window(history,name,**options)
    if any(r['state']=='running' for r in rows): raise RuntimeError('Running executions remain')
    return rows

def history_window_duration_budget(history,name,*,maximum_seconds,**options):
    if type(maximum_seconds) is not int or maximum_seconds<0: raise ValueError('Invalid budget')
    values=history_window_durations(history,name,**options)
    if any(v>maximum_seconds for v in values): raise RuntimeError('Execution duration exceeded')
    return values

def history_window_outcome_report(history,name,**options):
    from collections import Counter
    rows=history_window(history,name,**options);counts=Counter(r['state'] for r in rows)
    return {'total':len(rows),'terminal':counts['completed']+counts['failed'],'running':counts['running'],'failed':counts['failed']}

def history_sample_validate(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>1000:raise ValueError('Invalid sample')
    seen=set()
    for v in rows:
        if not isinstance(v,dict) or set(v)!={'id','state','started','finished'} or not isinstance(v['id'],str) or not v['id'] or v['id'] in seen or v['state'] not in ('completed','failed','running') or type(v['started']) is not int or v['started']<0 or (v['finished'] is not None if v['state']=='running' else type(v['finished']) is not int or v['finished']<v['started']):raise ValueError('Invalid execution')
        seen.add(v['id'])
    return tuple(dict(v) for v in rows)

def history_sample_percentile(rows,percentile):
    from math import ceil
    if type(percentile) not in (int,float) or not 0<percentile<=100:raise ValueError('Invalid percentile')
    values=sorted(v['finished']-v['started'] for v in history_sample_validate(rows) if v['finished'] is not None)
    return values[ceil(len(values)*percentile/100)-1] if values else None

def history_slo_policy(*,minimum_success=1,maximum_p95=60,minimum_samples=1):
    if type(minimum_success) not in (float,int) or not 0<=minimum_success<=1 or type(maximum_p95) is not int or maximum_p95<0 or type(minimum_samples) is not int or minimum_samples<1:raise ValueError('Invalid policy')
    return {'minimum_success':minimum_success,'maximum_p95':maximum_p95,'minimum_samples':minimum_samples}

def history_sample_slo(rows,policy):
    p=history_slo_policy(**policy);rows=history_sample_validate(rows);terminal=[v for v in rows if v['finished'] is not None];ratio=sum(v['state']=='completed' for v in terminal)/len(terminal) if terminal else None;p95=history_sample_percentile(rows,95)
    issues=tuple(k for k,v in [('samples',len(terminal)<p['minimum_samples']),('success',ratio is not None and ratio<p['minimum_success']),('duration',p95 is not None and p95>p['maximum_p95'])] if v)
    return {'ready':not issues,'issues':issues,'terminal':len(terminal),'success_ratio':ratio,'p95':p95}

def history_window_slo(history,name,policy,**options):
    return history_sample_slo(history_window(history,name,**options),policy)

def history_sample_require_slo(rows,policy):
    r=history_sample_slo(rows,policy)
    if not r['ready']:raise RuntimeError('Schedule SLO failed')
    return r

def history_sample_overlap(rows):
    rows=history_sample_validate(rows);events=[]
    for v in rows:
        if v['finished'] is not None and v['finished']>v['started']:events.extend([(v['started'],1),(v['finished'],-1)])
    active=peak=0
    for _,delta in sorted(events):active+=delta;peak=max(peak,active)
    return peak

def history_sample_require_overlap(rows,maximum):
    if type(maximum) is not int or maximum<0:raise ValueError('Invalid capacity')
    peak=history_sample_overlap(rows)
    if peak>maximum:raise RuntimeError('Execution overlap exceeded')
    return peak

def history_sample_digest(rows):
    import hashlib,json
    return hashlib.sha256(json.dumps(history_sample_validate(rows),sort_keys=True).encode()).hexdigest()

def history_sample_verify(rows,digest):
    import hmac
    rows=history_sample_validate(rows)
    if not isinstance(digest,str) or not hmac.compare_digest(history_sample_digest(rows),digest):raise ValueError('History mismatch')
    return rows
