from datetime import datetime,timezone,timedelta
from dataclasses import dataclass
@dataclass(frozen=True)
class ExecutionWindow:
    earliest: datetime
    deadline: datetime
    def __post_init__(self):
        if any(v.utcoffset() is None for v in (self.earliest,self.deadline)) or self.earliest.astimezone(timezone.utc)>=self.deadline.astimezone(timezone.utc): raise ValueError("Invalid window")
    def state(self,now):
        if now.utcoffset() is None: raise ValueError("Timezone required")
        now=now.astimezone(timezone.utc)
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
        if not isinstance(estimate,timedelta) or estimate<timedelta(0): raise ValueError('Invalid estimate')
        return self.ready(now) and estimate.total_seconds()<=self.remaining(now)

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
    if not isinstance(estimate,timedelta) or estimate<timedelta(0): raise ValueError('Invalid estimate')
    return window.deadline.astimezone(timezone.utc)-estimate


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
    if not isinstance(windows,dict) or len(windows)>1000 or any(not isinstance(v,ExecutionWindow) for v in windows.values()): raise ValueError('Invalid windows')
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
    window.state(now)
    return window_dispatch_at(window,now.astimezone(timezone.utc)+delay,estimate=estimate)


def window_dispatch_callback(window,now,dispatch,defer,*,estimate=timedelta(0)):
    from .orm_tools import sync_call
    if not callable(dispatch) or not callable(defer): raise TypeError('Callbacks required')
    row=window_admission(window,now,estimate=estimate)
    if row['state']=='ready': return sync_call(dispatch)
    if row['state']=='deferred': return sync_call(defer,row['dispatch_at'])
    return None
