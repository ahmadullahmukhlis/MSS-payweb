from dataclasses import dataclass
from datetime import datetime,timedelta,timezone

@dataclass(frozen=True)
class NotificationExpiry:
    created_at: datetime
    ttl: timedelta
    def __post_init__(self):
        if self.created_at.utcoffset() is None or not isinstance(self.ttl,timedelta) or self.ttl<=timedelta(0):
            raise ValueError("Invalid expiry")
    @property
    def expires_at(self):
        return self.created_at.astimezone(timezone.utc)+self.ttl
    def expired(self,now):
        if now.utcoffset() is None: raise ValueError("Timezone required")
        return now>=self.expires_at
    def remaining(self,now):
        self.expired(now)
        return max(timedelta(0),self.expires_at-now.astimezone(timezone.utc))

    @classmethod
    def until(cls,created_at,expires_at):
        if created_at.utcoffset() is None or expires_at.utcoffset() is None:
            raise ValueError("Timezone required")
        return cls(created_at,expires_at.astimezone(timezone.utc)-created_at.astimezone(timezone.utc))

    def active(self,now):
        if now.utcoffset() is None: raise ValueError('Timezone required')
        return self.created_at.astimezone(timezone.utc)<=now.astimezone(timezone.utc)<self.expires_at

    def age(self,now):
        if now.utcoffset() is None: raise ValueError('Timezone required')
        return max(timedelta(0),now.astimezone(timezone.utc)-self.created_at.astimezone(timezone.utc))

    def can_deliver(self,now,estimate=timedelta(0)):
        if not isinstance(estimate,timedelta) or estimate<timedelta(0): raise ValueError('Invalid delivery estimate')
        return self.active(now) and now.astimezone(timezone.utc)+estimate<self.expires_at

    def renew(self,now):
        if now.utcoffset() is None or now.astimezone(timezone.utc)<self.created_at.astimezone(timezone.utc): raise ValueError('Invalid renewal')
        return NotificationExpiry(now.astimezone(timezone.utc),self.ttl)

    def with_ttl(self,ttl):
        return NotificationExpiry(self.created_at,ttl)

    def extend(self,delta):
        if not isinstance(delta,timedelta) or delta<timedelta(0): raise ValueError('Invalid extension')
        return self.with_ttl(self.ttl+delta)

    def limit(self,deadline):
        if deadline.utcoffset() is None: raise ValueError('Timezone required')
        return NotificationExpiry.until(self.created_at,min(self.expires_at,deadline.astimezone(timezone.utc)))

    def as_dict(self):
        return {'created_at':self.created_at.astimezone(timezone.utc).isoformat(),'expires_at':self.expires_at.isoformat()}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={'created_at','expires_at'} or any(not isinstance(v,str) or len(v)>64 for v in value.values()): raise ValueError('Invalid expiry document')
        return cls.until(datetime.fromisoformat(value['created_at']),datetime.fromisoformat(value['expires_at']))

    def delivery_state(self,now):
        if now.utcoffset() is None: raise ValueError('Timezone required')
        return 'waiting' if now.astimezone(timezone.utc)<self.created_at.astimezone(timezone.utc) else 'expired' if self.expired(now) else 'active'


def expiry_delivery_at(expiry,now,*,estimate=timedelta(0)):
    expiry.delivery_state(now);candidate=max(expiry.created_at.astimezone(timezone.utc),now.astimezone(timezone.utc))
    return candidate if expiry.can_deliver(candidate,estimate) else None


def expiry_retry_at(expiry,now,delay,*,estimate=timedelta(0)):
    if not isinstance(delay,timedelta) or delay<timedelta(0): raise ValueError('Invalid delay')
    expiry.delivery_state(now)
    return expiry_delivery_at(expiry,now.astimezone(timezone.utc)+delay,estimate=estimate)


def expiry_batch_states(expiries,now):
    if not isinstance(expiries,dict) or len(expiries)>1000 or any(not isinstance(v,NotificationExpiry) for v in expiries.values()): raise ValueError('Invalid expiries')
    return {k:v.delivery_state(now) for k,v in expiries.items()}


def expiry_batch_active(expiries,now,*,estimate=timedelta(0)):
    expiry_batch_states(expiries,now)
    return tuple(k for k,v in expiries.items() if v.can_deliver(now,estimate))


def expiry_batch_purge(expiries,now):
    return tuple(k for k,v in expiry_batch_states(expiries,now).items() if v=='expired')


def expiry_delivery_order(expiries,now,*,estimate=timedelta(0)):
    return tuple(sorted(expiry_batch_active(expiries,now,estimate=estimate),key=lambda k:expiries[k].expires_at))


def expiry_earliest_deadline(expiries,now):
    rows=expiry_batch_active(expiries,now)
    return min((expiries[k].expires_at for k in rows),default=None)


def expiry_limit_batch(expiries,deadline):
    expiry_batch_states(expiries,deadline)
    return {k:v.limit(deadline) for k,v in expiries.items() if v.created_at.astimezone(timezone.utc)<deadline.astimezone(timezone.utc)}


def expiry_delivery_report(expiries,now):
    from collections import Counter
    return dict(Counter(expiry_batch_states(expiries,now).values()))


def expiry_dispatch(expiry,now,send,defer,*,estimate=timedelta(0)):
    from .orm_tools import sync_call
    if not callable(send) or not callable(defer): raise TypeError('Callbacks required')
    candidate=expiry_delivery_at(expiry,now,estimate=estimate)
    if candidate is None: return None
    return sync_call(send) if expiry.active(now) else sync_call(defer,candidate)

def expiry_remaining_seconds(expiry,now):
    return expiry.remaining(now).total_seconds()

def expiry_age_seconds(expiry,now):
    return expiry.age(now).total_seconds()

def expiry_fraction(expiry,now):
    return min(1.0,expiry.age(now)/expiry.ttl)

def expiry_latest_start(expiry,estimate):
    if not isinstance(estimate,timedelta) or estimate<timedelta(0): raise ValueError("Invalid estimate")
    candidate=expiry.expires_at-estimate
    return candidate if candidate>expiry.created_at.astimezone(timezone.utc) else None

def expiry_slack(expiry,now,estimate):
    candidate=expiry_delivery_at(expiry,now,estimate=estimate)
    return None if candidate is None else (expiry.expires_at-candidate-estimate).total_seconds()

def expiry_estimated_batch(expiries,estimates,now):
    expiry_batch_states(expiries,now)
    if not isinstance(estimates,dict) or estimates.keys()!=expiries.keys(): raise ValueError("Missing estimates")
    return {k:expiry_delivery_at(v,now,estimate=estimates[k]) for k,v in expiries.items()}

def expiry_estimated_order(expiries,estimates,now):
    rows=expiry_estimated_batch(expiries,estimates,now)
    return tuple(sorted((k for k,v in rows.items() if v is not None and expiries[k].active(now)),key=lambda k:expiry_slack(expiries[k],now,estimates[k])))

def expiry_next_delivery(expiries,estimates,now):
    rows=expiry_estimated_batch(expiries,estimates,now)
    return min((v for v in rows.values() if v is not None),default=None)

def expiry_batch_documents(expiries):
    if not isinstance(expiries,dict) or len(expiries)>1000 or any(not isinstance(k,str) or not k or not isinstance(v,NotificationExpiry) for k,v in expiries.items()): raise ValueError("Invalid expiry inventory")
    return {k:v.as_dict() for k,v in expiries.items()}

def expiry_batch_from_documents(rows):
    if not isinstance(rows,dict) or len(rows)>1000 or any(not isinstance(k,str) or not k for k in rows): raise ValueError("Invalid expiry inventory")
    return {k:NotificationExpiry.from_dict(v) for k,v in rows.items()}

def expiry_batch_waiting(expiries,now):
    return tuple(k for k,v in expiry_batch_states(expiries,now).items() if v=='waiting')

def expiry_remaining_inventory(expiries,now):
    expiry_batch_states(expiries,now)
    return {k:v.remaining(now) for k,v in expiries.items()}

def expiry_delivery_inventory(expiries,now,*,estimate=timedelta(0)):
    expiry_batch_states(expiries,now)
    return {k:expiry_delivery_at(v,now,estimate=estimate) for k,v in expiries.items()}

def expiry_retry_inventory(expiries,now,delay,*,estimate=timedelta(0)):
    expiry_batch_states(expiries,now)
    return {k:expiry_retry_at(v,now,delay,estimate=estimate) for k,v in expiries.items()}

def expiry_expiring_within(expiries,now,window):
    if not isinstance(window,timedelta) or window<timedelta(0): raise ValueError('Invalid window')
    return tuple(k for k in expiry_batch_active(expiries,now) if expiries[k].remaining(now)<=window)

def expiry_require_active(expiries,now,*,estimate=timedelta(0)):
    active=expiry_batch_active(expiries,now,estimate=estimate)
    if len(active)!=len(expiries): raise RuntimeError('Notification not deliverable')
    return active

def expiry_inventory_document(expiries):
    if not isinstance(expiries,dict) or len(expiries)>1000 or any(not isinstance(k,str) or not k or not isinstance(v,NotificationExpiry) for k,v in expiries.items()): raise ValueError('Invalid inventory')
    return {k:v.as_dict() for k,v in expiries.items()}

def expiry_inventory_from_document(document):
    if not isinstance(document,dict) or len(document)>1000 or any(not isinstance(k,str) or not k for k in document): raise ValueError('Invalid document')
    return {k:NotificationExpiry.from_dict(v) for k,v in document.items()}

def expiry_dispatch_plan(expiries,now,*,estimate=timedelta(0)):
    states=expiry_batch_states(expiries,now);candidates=expiry_delivery_inventory(expiries,now,estimate=estimate)
    return {'send':tuple(k for k,v in candidates.items() if v is not None and states[k]=='active'),'defer':{k:v for k,v in candidates.items() if v is not None and states[k]=='waiting'},'drop':tuple(k for k,v in candidates.items() if v is None)}

def expiry_latest_delivery(expiry,estimate):
    if not isinstance(expiry,NotificationExpiry) or not isinstance(estimate,timedelta) or estimate<timedelta(0): raise ValueError('Invalid estimate')
    latest=expiry.expires_at-estimate-timedelta(microseconds=1)
    return latest if latest>=expiry.created_at else None

def expiry_batch_schedule(expiries,now,*,estimate=timedelta(0),maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(expiries,dict) or len(expiries)>maximum:raise ValueError("Invalid expiry inventory")
    expiry_batch_states(expiries,now)
    return {k:expiry_delivery_at(v,now,estimate=estimate) for k,v in expiries.items()}

def expiry_schedule_partition(schedule,now):
    if not isinstance(now,datetime) or now.utcoffset() is None:raise ValueError("Aware clock required")
    return {"due":tuple(k for k,v in schedule.items() if v is not None and v<=now),"deferred":tuple(k for k,v in schedule.items() if v is not None and v>now),"suppressed":tuple(k for k,v in schedule.items() if v is None)}

def expiry_retry_schedule(expiries,now,delays,*,estimate=timedelta(0)):
    expiry_batch_states(expiries,now)
    if not isinstance(delays,dict) or delays.keys()!=expiries.keys():raise ValueError("Retry inventory mismatch")
    return {k:expiry_retry_at(v,now,delays[k],estimate=estimate) for k,v in expiries.items()}

def expiry_schedule_report(schedule,now):
    return {k:len(v) for k,v in expiry_schedule_partition(schedule,now).items()}

def expiry_schedule_authorize(schedule,*,actor,authorize):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k,v) is not True for k,v in schedule.items() if v is not None):raise PermissionError("Notification dispatch denied")
    return schedule

def expiry_dispatch_batch(expiries,now,send,defer,*,actor,authorize,estimate=timedelta(0)):
    from .orm_tools import sync_call
    if not callable(send) or not callable(defer):raise TypeError("Expected callbacks")
    schedule=expiry_schedule_authorize(expiry_batch_schedule(expiries,now,estimate=estimate),actor=actor,authorize=authorize)
    partition=expiry_schedule_partition(schedule,now)
    return {"sent":{k:sync_call(send,k) for k in partition["due"]},"deferred":{k:sync_call(defer,k,schedule[k]) for k in partition["deferred"]},"suppressed":partition["suppressed"]}

def expiry_schedule_documents(schedule):
    return {k:None if v is None else v.astimezone(timezone.utc).isoformat() for k,v in schedule.items()}

def expiry_schedule_load(document):
    if not isinstance(document,dict) or len(document)>1000:raise ValueError("Invalid schedule")
    result={}
    for k,v in document.items():
        if v is None:result[k]=None;continue
        if not isinstance(v,str) or len(v)>64:raise ValueError("Invalid timestamp")
        stamp=datetime.fromisoformat(v)
        if stamp.utcoffset() is None:raise ValueError("Aware timestamp required")
        result[k]=stamp.astimezone(timezone.utc)
    return result

def expiry_schedule_changes(previous,current):
    if previous.keys()!=current.keys():raise ValueError("Schedule inventory changed")
    return {k:{"previous":previous[k],"current":current[k]} for k in previous if previous[k]!=current[k]}

def expiry_due_handler(expiry,clock,handler,*,estimate=timedelta(0)):
    from .orm_tools import sync_call
    if not callable(clock) or not callable(handler):raise TypeError("Expected callbacks")
    def execute(*args,**kwargs):
        if not expiry.can_deliver(sync_call(clock),estimate):return {"sent":False}
        return {"sent":True,"result":sync_call(handler,*args,**kwargs)}
    return execute


def async_expiry_due_handler(expiry,clock,handler,*,estimate=timedelta(0)):
    """Build an awaitable delivery callback that rechecks expiry at execution."""
    from inspect import isawaitable
    if not isinstance(expiry,NotificationExpiry) or not callable(clock) or not callable(handler):
        raise TypeError("Expected expiry and callbacks")
    if not isinstance(estimate,timedelta) or estimate<timedelta(0):
        raise ValueError("Invalid delivery estimate")
    async def execute(*args,**kwargs):
        now=clock()
        if isawaitable(now):now=await now
        if not expiry.can_deliver(now,estimate):return {"sent":False}
        result=handler(*args,**kwargs)
        if isawaitable(result):result=await result
        return {"sent":True,"result":result}
    return execute
