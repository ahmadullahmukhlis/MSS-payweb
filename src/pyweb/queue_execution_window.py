from datetime import datetime,timezone,timedelta
from dataclasses import dataclass

def _utc(value):
    if not isinstance(value,datetime) or value.utcoffset() is None:raise ValueError("Aware timestamp required")
    try:return value.astimezone(timezone.utc)
    except (OverflowError,ValueError):raise ValueError("Invalid timestamp") from None

def _estimate(value):
    if not isinstance(value,timedelta) or value<timedelta(0):raise ValueError("Invalid estimate")
    return value
@dataclass(frozen=True)
class ExecutionWindow:
    earliest: datetime
    deadline: datetime
    def __post_init__(self):
        earliest,deadline=map(_utc,(self.earliest,self.deadline))
        if earliest>=deadline:raise ValueError("Invalid window")
        object.__setattr__(self,"earliest",earliest)
        object.__setattr__(self,"deadline",deadline)
    def state(self,now):
        now=_utc(now)
        if now<self.earliest.astimezone(timezone.utc): return "waiting"
        if now>=self.deadline.astimezone(timezone.utc): return "expired"
        return "ready"
    def remaining(self,now):
        self.state(now)
        return max(0,(self.deadline.astimezone(timezone.utc)-now.astimezone(timezone.utc)).total_seconds())

    def duration(self):
        return self.deadline.astimezone(timezone.utc)-self.earliest.astimezone(timezone.utc)

    def wait_seconds(self,now):
        self.state(now)
        return max(0,(self.earliest.astimezone(timezone.utc)-now.astimezone(timezone.utc)).total_seconds())

    def ready(self,now):
        return self.state(now)=='ready'

    def expired(self,now):
        return self.state(now)=='expired'

    def fits(self,now,estimate):
        _estimate(estimate)
        now=_utc(now)
        return self.ready(now) and estimate<=self.deadline-now

    def shift(self,delta):
        if not isinstance(delta,timedelta): raise TypeError('Expected timedelta')
        return ExecutionWindow(self.earliest.astimezone(timezone.utc)+delta,self.deadline.astimezone(timezone.utc)+delta)

    def intersection(self,other):
        if not isinstance(other,ExecutionWindow): raise TypeError('Expected window')
        a=max(self.earliest.astimezone(timezone.utc),other.earliest.astimezone(timezone.utc));b=min(self.deadline.astimezone(timezone.utc),other.deadline.astimezone(timezone.utc))
        return ExecutionWindow(a,b) if a<b else None

    def as_dict(self):
        return {'earliest':self.earliest.astimezone(timezone.utc).isoformat(),'deadline':self.deadline.astimezone(timezone.utc).isoformat()}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={'earliest','deadline'} or any(not isinstance(v,str) or len(v)>64 for v in value.values()): raise ValueError('Invalid window document')
        return cls(**{k:datetime.fromisoformat(v) for k,v in value.items()})

    def plan(self,now):
        return {'state':self.state(now),'wait_seconds':self.wait_seconds(now),'remaining_seconds':self.remaining(now)}


def window_latest_start(window,estimate):
    _estimate(estimate)
    try:return window.deadline.astimezone(timezone.utc)-estimate
    except OverflowError:raise ValueError("Estimate exceeds timestamp range") from None


def window_dispatch_at(window,now,*,estimate=timedelta(0)):
    window.state(now);candidate=max(window.earliest.astimezone(timezone.utc),now.astimezone(timezone.utc))
    return candidate if window.fits(candidate,estimate) else None


def window_admission(window,now,*,estimate=timedelta(0)):
    candidate=window_dispatch_at(window,now,estimate=estimate)
    return {'state':'rejected' if candidate is None else 'ready' if window.ready(now) else 'deferred','dispatch_at':candidate}


def window_limit_deadline(window,deadline):
    if deadline.utcoffset() is None: raise ValueError('Aware deadline required')
    end=min(window.deadline.astimezone(timezone.utc),deadline.astimezone(timezone.utc));start=window.earliest.astimezone(timezone.utc)
    return ExecutionWindow(start,end) if start<end else None


def window_intersect_many(windows):
    from itertools import islice
    rows=tuple(islice(windows,101))
    if not 1<=len(rows)<=100 or any(not isinstance(v,ExecutionWindow) for v in rows): raise ValueError('Invalid windows')
    result=rows[0]
    for row in rows[1:]:
        result=result.intersection(row)
        if result is None: break
    return result


def window_admission_batch(windows,now,*,estimate=timedelta(0)):
    now=_utc(now);_estimate(estimate)
    if not isinstance(windows,dict) or len(windows)>1000 or any(not isinstance(v,ExecutionWindow) for v in windows.values()):raise ValueError('Invalid windows')
    return {k:window_admission(v,now,estimate=estimate) for k,v in windows.items()}


def window_ready_order(windows,now,*,estimate=timedelta(0)):
    rows=window_admission_batch(windows,now,estimate=estimate)
    return tuple(k for k in sorted(windows,key=lambda k:windows[k].deadline.astimezone(timezone.utc)) if rows[k]['state']=='ready')


def window_capacity_plan(windows,now,*,slots,estimate=timedelta(0)):
    if type(slots) is not int or not 0<=slots<=1000: raise ValueError('Invalid capacity')
    rows=window_ready_order(windows,now,estimate=estimate)
    return {'dispatch':rows[:slots],'waiting':rows[slots:]}


def window_retry_at(window,now,delay,*,estimate=timedelta(0)):
    if not isinstance(delay,timedelta) or delay<timedelta(0): raise ValueError('Invalid retry delay')
    now=_utc(now);_estimate(estimate)
    try:candidate=now+delay
    except OverflowError:return None
    return window_dispatch_at(window,candidate,estimate=estimate)


def window_dispatch_callback(window,now,dispatch,defer,*,estimate=timedelta(0)):
    from .orm_tools import sync_call
    if not callable(dispatch) or not callable(defer): raise TypeError('Callbacks required')
    row=window_admission(window,now,estimate=estimate)
    if row['state']=='ready': return sync_call(dispatch)
    if row['state']=='deferred': return sync_call(defer,row['dispatch_at'])
    return None

def window_contains(window,other):
    if not isinstance(window,ExecutionWindow) or not isinstance(other,ExecutionWindow): raise TypeError("Expected windows")
    return window.earliest.astimezone(timezone.utc)<=other.earliest.astimezone(timezone.utc) and other.deadline.astimezone(timezone.utc)<=window.deadline.astimezone(timezone.utc)

def window_overlaps(window,other):
    return window.intersection(other) is not None

def window_split(window,instant):
    if not isinstance(instant,datetime) or instant.utcoffset() is None: raise ValueError("Aware clock required")
    instant=instant.astimezone(timezone.utc)
    if not window.earliest.astimezone(timezone.utc)<instant<window.deadline.astimezone(timezone.utc): raise ValueError("Split outside window")
    return ExecutionWindow(window.earliest,instant),ExecutionWindow(instant,window.deadline)

def window_delay_start(window,instant):
    if not isinstance(instant,datetime) or instant.utcoffset() is None: raise ValueError("Aware clock required")
    earliest=max(window.earliest.astimezone(timezone.utc),instant.astimezone(timezone.utc))
    return ExecutionWindow(earliest,window.deadline) if earliest<window.deadline.astimezone(timezone.utc) else None

def window_slack(window,now,estimate):
    candidate=window_dispatch_at(window,now,estimate=estimate)
    return None if candidate is None else (window.deadline.astimezone(timezone.utc)-candidate-estimate).total_seconds()

def window_estimated_batch(windows,estimates,now):
    if not isinstance(estimates,dict) or not isinstance(windows,dict) or set(estimates)!=set(windows): raise ValueError("Missing job estimates")
    window_admission_batch(windows,now)
    return {k:window_admission(w,now,estimate=estimates[k]) for k,w in windows.items()}

def window_estimated_order(windows,estimates,now):
    rows=window_estimated_batch(windows,estimates,now)
    return tuple(sorted((k for k,v in rows.items() if v["state"]=="ready"),key=lambda k:(window_slack(windows[k],now,estimates[k]),windows[k].deadline.astimezone(timezone.utc))))

def window_serial_plan(windows,estimates,now):
    """Greedy least-slack ordering; return unscheduled jobs instead of claiming optimality."""
    rows=window_estimated_batch(windows,estimates,now)
    pending=list(windows)
    cursor=now.astimezone(timezone.utc)
    scheduled=[]
    rejected=[]
    while pending:
        candidates=[]
        for key in pending:
            start=window_dispatch_at(windows[key],cursor,estimate=estimates[key])
            if start is None: rejected.append(key)
            else: candidates.append((key,start))
        pending=[k for k,_ in candidates]
        if not candidates: break
        key,start=min(candidates,key=lambda row:(row[1],window_latest_start(windows[row[0]],estimates[row[0]])))
        cursor=start+estimates[key]
        scheduled.append({"job":key,"start":start,"finish":cursor})
        pending.remove(key)
    return {"scheduled":tuple(scheduled),"rejected":tuple(rejected)}

def window_batch_report(windows,estimates,now):
    from collections import Counter
    return dict(Counter(row["state"] for row in window_estimated_batch(windows,estimates,now).values()))

def window_next_dispatch(windows,estimates,now):
    rows=window_estimated_batch(windows,estimates,now)
    return min((v["dispatch_at"] for v in rows.values() if v["dispatch_at"] is not None),default=None)

def window_plan_validate(plan,windows,estimates,now):
    window_estimated_batch(windows,estimates,now)
    if not isinstance(plan,dict) or set(plan)!={'scheduled','rejected'} or not isinstance(plan['scheduled'],(list,tuple)) or not isinstance(plan['rejected'],(list,tuple)) or len(plan['scheduled'])+len(plan['rejected'])!=len(windows):raise ValueError('Invalid plan')
    seen=set();cursor=now.astimezone(timezone.utc)
    for row in plan['scheduled']:
        if not isinstance(row,dict) or set(row)!={'job','start','finish'}: raise ValueError('Invalid scheduled row')
        key=row['job'];start=_utc(row['start']);finish=_utc(row['finish'])
        if key not in windows or key in seen or start<cursor or not windows[key].fits(start,estimates[key]) or finish-start!=estimates[key]:raise ValueError('Invalid schedule')
        seen.add(key);cursor=finish.astimezone(timezone.utc)
    for key in plan['rejected']:
        if key not in windows or key in seen: raise ValueError('Invalid rejected job')
        seen.add(key)
    if seen!=windows.keys(): raise ValueError('Incomplete schedule')
    return plan

def window_plan_job_ids(plan):
    return tuple(row['job'] for row in plan['scheduled'])

def window_plan_finish(plan,now):
    return plan['scheduled'][-1]['finish'] if plan['scheduled'] else now

def window_plan_busy_seconds(plan):
    return sum((_utc(row['finish'])-_utc(row['start'])).total_seconds() for row in plan['scheduled'])

def window_plan_idle_seconds(plan,now):
    return (_utc(window_plan_finish(plan,now))-_utc(now)).total_seconds()-window_plan_busy_seconds(plan)

def window_plan_slacks(plan,windows):
    return {row['job']:(windows[row['job']].deadline.astimezone(timezone.utc)-row['finish'].astimezone(timezone.utc)).total_seconds() for row in plan['scheduled']}

def window_plan_require_complete(plan,windows,estimates,now):
    window_plan_validate(plan,windows,estimates,now)
    if plan['rejected']: raise ValueError('Jobs rejected')
    return plan

def window_plan_utilization(plan,now):
    from fractions import Fraction
    elapsed=(_utc(window_plan_finish(plan,now))-_utc(now))//timedelta(microseconds=1)
    busy=sum((_utc(r['finish'])-_utc(r['start']))//timedelta(microseconds=1) for r in plan['scheduled'])
    return Fraction(busy,elapsed) if elapsed else None

def window_plan_report(plan,windows,estimates,now):
    window_plan_validate(plan,windows,estimates,now)
    return {'scheduled':len(plan['scheduled']),'rejected':len(plan['rejected']),'busy_seconds':window_plan_busy_seconds(plan),'idle_seconds':window_plan_idle_seconds(plan,now),'finish':window_plan_finish(plan,now)}

def window_verified_serial_plan(windows,estimates,now):
    return window_plan_validate(window_serial_plan(windows,estimates,now),windows,estimates,now)

def window_parallel_plan(windows,estimates,now,*,workers=1):
    window_estimated_batch(windows,estimates,now)
    if type(workers) is not int or not 1<=workers<=100: raise ValueError('Invalid worker count')
    cursors=[now.astimezone(timezone.utc)]*workers; scheduled=[]; rejected=[]
    for key in sorted(windows,key=lambda k:window_latest_start(windows[k],estimates[k])):
        candidates=[(start,i) for i,cursor in enumerate(cursors) if (start:=window_dispatch_at(windows[key],cursor,estimate=estimates[key])) is not None]
        if not candidates: rejected.append(key);continue
        start,i=min(candidates);finish=start+estimates[key];cursors[i]=finish
        scheduled.append({'job':key,'worker':i,'start':start,'finish':finish})
    return {'workers':workers,'scheduled':tuple(scheduled),'rejected':tuple(rejected)}

def window_parallel_validate(plan,windows,estimates,now):
    if not isinstance(plan,dict) or set(plan)!={'workers','scheduled','rejected'} or type(plan['workers']) is not int or not 1<=plan['workers']<=100: raise ValueError('Invalid plan')
    window_estimated_batch(windows,estimates,now);seen=set();cursors=[now.astimezone(timezone.utc)]*plan['workers']
    for row in plan['scheduled']:
        k,i,a,b=(row[v] for v in ('job','worker','start','finish'))
        if type(i) is not int or not 0<=i<len(cursors) or k not in windows or k in seen or a<cursors[i] or not windows[k].fits(a,estimates[k]) or b-a!=estimates[k]: raise ValueError('Invalid schedule')
        seen.add(k);cursors[i]=b
    for k in plan['rejected']:
        if k not in windows or k in seen: raise ValueError('Invalid rejection')
        seen.add(k)
    if seen!=windows.keys(): raise ValueError('Incomplete schedule')
    return plan

def window_parallel_require_complete(plan,windows,estimates,now):
    row=window_parallel_validate(plan,windows,estimates,now)
    if row['rejected']: raise ValueError('Rejected jobs')
    return row

def window_parallel_worker_jobs(plan):
    return {i:tuple(r['job'] for r in plan['scheduled'] if r['worker']==i) for i in range(plan['workers'])}

def window_parallel_finish(plan,now):
    return max((r['finish'] for r in plan['scheduled']),default=now)

def window_parallel_busy(plan):
    return {i:sum((r['finish']-r['start']).total_seconds() for r in plan['scheduled'] if r['worker']==i) for i in range(plan['workers'])}

def window_parallel_utilization(plan,now):
    elapsed=(window_parallel_finish(plan,now)-now).total_seconds()*plan['workers']
    return sum(window_parallel_busy(plan).values())/elapsed if elapsed else None

def window_parallel_report(plan,windows,estimates,now):
    window_parallel_validate(plan,windows,estimates,now)
    return {'scheduled':len(plan['scheduled']),'rejected':len(plan['rejected']),'finish':window_parallel_finish(plan,now),'utilization':window_parallel_utilization(plan,now)}

def window_parallel_minimum(windows,estimates,now,*,maximum=10):
    if type(maximum) is not int or not 1<=maximum<=100: raise ValueError('Invalid maximum')
    for n in range(1,maximum+1):
        plan=window_parallel_plan(windows,estimates,now,workers=n)
        if not plan['rejected']: return plan
    return None

def window_parallel_deadline_gate(plan,windows,estimates,now,deadline):
    window_parallel_require_complete(plan,windows,estimates,now)
    if deadline.utcoffset() is None or window_parallel_finish(plan,now)>deadline: raise ValueError('Deadline exceeded')
    return plan


def parallel_window_plan(windows,estimates,now,*,workers):
    if type(workers) is not int or not 1<=workers<=100:raise ValueError("Invalid worker count")
    window_estimated_batch(windows,estimates,now)
    clocks=[now.astimezone(timezone.utc)]*workers;pending=list(windows);scheduled=[];rejected=[]
    while pending:
        worker=min(range(workers),key=lambda i:(clocks[i],i));cursor=clocks[worker]
        candidates=[(k,window_dispatch_at(windows[k],cursor,estimate=estimates[k])) for k in pending]
        rejected.extend(k for k,start in candidates if start is None)
        candidates=[(k,start) for k,start in candidates if start is not None]
        if not candidates:break
        key,start=min(candidates,key=lambda v:(v[1],window_latest_start(windows[v[0]],estimates[v[0]])))
        finish=start+estimates[key];clocks[worker]=finish
        scheduled.append({"job":key,"worker":worker,"start":start,"finish":finish})
        pending=[k for k,_ in candidates if k!=key]
    return {"workers":workers,"scheduled":tuple(scheduled),"rejected":tuple(rejected)}

def parallel_window_validate(plan,windows,estimates,now):
    window_estimated_batch(windows,estimates,now)
    count=plan["workers"]
    if type(count) is not int or not 1<=count<=100:raise ValueError("Invalid workers")
    seen=set()
    for i in range(count):
        rows=sorted((r for r in plan["scheduled"] if r["worker"]==i),key=lambda r:r["start"])
        keys={r["job"] for r in rows}
        if len(keys)!=len(rows) or seen&keys:raise ValueError("Duplicate job")
        window_plan_validate({"scheduled":tuple({k:r[k] for k in ("job","start","finish")} for r in rows),"rejected":()}, {k:windows[k] for k in keys},{k:estimates[k] for k in keys},now)
        seen.update(keys)
    rejected=plan["rejected"]
    if len(seen)!=len(plan["scheduled"]) or len(set(rejected))!=len(rejected) or seen&set(rejected) or seen|set(rejected)!=windows.keys():raise ValueError("Invalid inventory")
    return plan

def parallel_window_worker_load(plan):
    return {i:sum((r["finish"]-r["start"]).total_seconds() for r in plan["scheduled"] if r["worker"]==i) for i in range(plan["workers"])}

def parallel_window_makespan(plan,now):
    return (max((r["finish"] for r in plan["scheduled"]),default=now)-now).total_seconds()

def parallel_window_utilization(plan,now):
    duration=parallel_window_makespan(plan,now)
    return sum(parallel_window_worker_load(plan).values())/(duration*plan["workers"]) if duration else None

def parallel_window_require(plan,windows,estimates,now):
    parallel_window_validate(plan,windows,estimates,now)
    if plan["rejected"]:raise RuntimeError("Unscheduled jobs")
    return plan

def parallel_window_dispatches(plan,now):
    return tuple(r for r in plan["scheduled"] if r["start"]<=now<r["finish"])

def parallel_window_waiting(plan,now):
    return tuple(r for r in plan["scheduled"] if r["start"]>now)

def parallel_window_report(plan,now):
    return {"workers":plan["workers"],"scheduled":len(plan["scheduled"]),"rejected":len(plan["rejected"]),"makespan":parallel_window_makespan(plan,now),"utilization":parallel_window_utilization(plan,now)}

def parallel_window_compare(windows,estimates,now,counts):
    if not isinstance(counts,(tuple,list)) or not 1<=len(counts)<=20 or len(set(counts))!=len(counts):raise ValueError("Invalid worker selection")
    return {n:parallel_window_report(parallel_window_plan(windows,estimates,now,workers=n),now) for n in counts}


async def window_dispatch_async(window,now,dispatch,defer,*,estimate=timedelta(0)):
    """Return admission metadata and await only the admitted callback."""
    from inspect import isawaitable
    if not callable(dispatch) or not callable(defer):raise TypeError("Callbacks required")
    row=window_admission(window,now,estimate=estimate)
    if row["state"]=="rejected":return row
    result=dispatch() if row["state"]=="ready" else defer(row["dispatch_at"])
    if isawaitable(result):result=await result
    return {**row,"result":result}
