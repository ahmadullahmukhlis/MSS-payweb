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
