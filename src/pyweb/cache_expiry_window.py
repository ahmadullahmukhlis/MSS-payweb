from dataclasses import dataclass
from datetime import datetime,timedelta,timezone

def _aware(value):
    if not isinstance(value,datetime) or value.utcoffset() is None:raise ValueError("Aware timestamp required")
    try:return value.astimezone(timezone.utc)
    except (OverflowError,ValueError):raise ValueError("Invalid timestamp") from None

def _duration(value):
    if not isinstance(value,timedelta) or value<timedelta(0) or value//timedelta(microseconds=1)>10**18:
        raise ValueError("Invalid expiry duration")
    return value
@dataclass(frozen=True)
class ExpiryWindow:
    created:datetime
    fresh:timedelta
    stale:timedelta
    def __post_init__(self):
        created=_aware(self.created)
        _duration(self.fresh);_duration(self.stale)
        try:created+self.fresh+self.stale
        except OverflowError:raise ValueError("Expiry deadline out of range") from None
        object.__setattr__(self,"created",created)
    def state(self,now):
        elapsed=_aware(now)-self.created
        if elapsed<timedelta(0):return "expired"
        if elapsed<self.fresh: return "fresh"
        if elapsed<self.fresh+self.stale: return "stale"
        return "expired"

    @property
    def fresh_until(self):
        return self.created.astimezone(timezone.utc)+self.fresh

    @property
    def expires_at(self):
        return self.fresh_until+self.stale

    def fresh_remaining(self,now):
        now=_aware(now)
        return timedelta(0) if now<self.created else max(timedelta(0),self.fresh_until-now)

    def stale_remaining(self,now):
        now=_aware(now)
        return timedelta(0) if now<self.created else max(timedelta(0),self.expires_at-max(self.fresh_until,now))

    def remaining(self,now):
        now=_aware(now)
        return timedelta(0) if now<self.created else max(timedelta(0),self.expires_at-now)

    def is_fresh(self,now):
        return self.state(now)=='fresh'

    def is_stale(self,now):
        return self.state(now)=='stale'

    def expired(self,now):
        return self.state(now)=='expired'

    def renew(self,now):
        if not isinstance(now,datetime) or now.utcoffset() is None or now.astimezone(timezone.utc)<self.created.astimezone(timezone.utc): raise ValueError('Invalid renewal')
        return ExpiryWindow(now.astimezone(timezone.utc),self.fresh,self.stale)

    def with_lifetimes(self,fresh,stale):
        return ExpiryWindow(self.created,fresh,stale)

    def as_dict(self):
        return {'created':self.created.astimezone(timezone.utc).isoformat(),'fresh_us':self.fresh//timedelta(microseconds=1),'stale_us':self.stale//timedelta(microseconds=1)}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={'created','fresh_us','stale_us'} or not isinstance(value['created'],str) or len(value['created'])>64 or any(type(value[k]) is not int or not 0<=value[k]<=10**18 for k in ('fresh_us','stale_us')): raise ValueError('Invalid expiry document')
        return cls(datetime.fromisoformat(value['created']),timedelta(microseconds=value['fresh_us']),timedelta(microseconds=value['stale_us']))

    def read_policy(self,now,*,allow_stale=True):
        if type(allow_stale) is not bool: raise TypeError('Expected boolean')
        state=self.state(now)
        return {'state':state,'serve':state=='fresh' or state=='stale' and allow_stale,'refresh':state!='fresh'}


def expiry_from_deadlines(created,fresh_until,expires_at):
    if any(not isinstance(v,datetime) or v.utcoffset() is None for v in (created,fresh_until,expires_at)): raise ValueError('Aware timestamps required')
    a,b,c=(v.astimezone(timezone.utc) for v in (created,fresh_until,expires_at))
    return ExpiryWindow(a,b-a,c-b)


def expiry_age(window,now):
    window.state(now)
    return max(timedelta(0),now.astimezone(timezone.utc)-window.created.astimezone(timezone.utc))


def expiry_refresh_at(window,*,lead=timedelta(0)):
    if not isinstance(lead,timedelta) or lead<timedelta(0): raise ValueError('Invalid refresh lead')
    return window.fresh_until-min(lead,window.fresh)


def expiry_refresh_due(window,now,*,lead=timedelta(0)):
    window.state(now)
    return now.astimezone(timezone.utc)>=expiry_refresh_at(window,lead=lead)


def expiry_ttl_seconds(window,now):
    return window.remaining(now).total_seconds()


def expiry_extend_stale(window,delta):
    if not isinstance(delta,timedelta) or delta<timedelta(0): raise ValueError('Invalid extension')
    return ExpiryWindow(window.created,window.fresh,window.stale+delta)


def expiry_cap(window,deadline):
    if not isinstance(deadline,datetime) or deadline.utcoffset() is None: raise ValueError('Aware deadline required')
    a=window.created.astimezone(timezone.utc);end=min(window.expires_at,max(a,deadline.astimezone(timezone.utc)));fresh=min(window.fresh_until,end)
    return expiry_from_deadlines(a,fresh,end)


def expiry_inventory(windows,now):
    _aware(now)
    if not isinstance(windows,dict) or len(windows)>1000 or any(not isinstance(v,ExpiryWindow) for v in windows.values()): raise ValueError('Invalid expiry inventory')
    return {k:v.state(now) for k,v in windows.items()}


def expiry_refresh_candidates(windows,now,*,lead=timedelta(0)):
    expiry_inventory(windows,now)
    _duration(lead)
    return tuple(k for k,v in sorted(windows.items(),key=lambda item:item[1].fresh_until) if expiry_refresh_due(v,now,lead=lead))


def expiry_read_or_refresh(window,now,value,refresh,*,allow_stale=True):
    from .orm_tools import sync_call
    if not callable(refresh): raise TypeError('Expected refresh callback')
    policy=window.read_policy(now,allow_stale=allow_stale)
    return value if policy['serve'] else sync_call(refresh)

def expiry_total_lifetime(window):
    return window.fresh+window.stale

def expiry_staleness(window,now):
    window.state(now)
    return max(timedelta(0),now.astimezone(timezone.utc)-window.fresh_until)

def expiry_renew_many(windows,now):
    expiry_inventory(windows,now)
    return {k:v.renew(now) for k,v in windows.items()}

def expiry_state_counts(windows,now):
    from collections import Counter
    counts=Counter(expiry_inventory(windows,now).values())
    return {k:counts[k] for k in ('fresh','stale','expired')}

def expiry_select_state(windows,now,state):
    if state not in ('fresh','stale','expired'): raise ValueError('Invalid expiry state')
    return tuple(k for k,v in expiry_inventory(windows,now).items() if v==state)

def expiry_earliest_deadline(windows,now):
    expiry_inventory(windows,now)
    return min((v.expires_at for v in windows.values() if not v.expired(now)),default=None)

def expiry_cap_many(windows,deadline):
    expiry_inventory(windows,deadline)
    return {k:expiry_cap(v,deadline) for k,v in windows.items()}

def expiry_ttl_inventory(windows,now):
    expiry_inventory(windows,now)
    return {k:expiry_ttl_seconds(v,now) for k,v in windows.items()}

def expiry_can_serve(window,now,*,allow_stale=True):
    return window.read_policy(now,allow_stale=allow_stale)['serve']

def expiry_read_inventory(windows,now,*,allow_stale=True):
    expiry_inventory(windows,now)
    if type(allow_stale) is not bool: raise ValueError('Invalid stale policy')
    return {k:v.read_policy(now,allow_stale=allow_stale) for k,v in windows.items()}


def expiry_refresh_schedule(windows, now, *, lead=timedelta(0), limit=100):
    """Select due keys by urgency without refreshing or changing entries."""
    if not isinstance(now,datetime) or now.utcoffset() is None:
        raise ValueError("Aware clock required")
    if type(limit) is not int or not 1 <= limit <= 1000:
        raise ValueError("Invalid refresh limit")
    if not isinstance(lead,timedelta) or lead < timedelta(0):
        raise ValueError("Invalid refresh lead")
    states = expiry_inventory(windows,now)
    priority = {"expired":0,"stale":1,"fresh":2}
    due = [(key,window) for key,window in windows.items()
           if expiry_refresh_due(window,now,lead=lead)]
    due.sort(key=lambda item:(priority[states[item[0]]],item[1].expires_at,item[1].fresh_until))
    rows = tuple({"key":key,"state":states[key],"refresh_at":expiry_refresh_at(window,lead=lead),
                  "expires_at":window.expires_at,"ttl_seconds":expiry_ttl_seconds(window,now)}
                 for key,window in due[:limit])
    return {"selected":rows,"due":len(due),"deferred":len(due)-len(rows)}

def expiry_merge_limits(window,*,fresh_limit,stale_limit):
    """Apply independent lifetime ceilings without extending an entry."""
    if not isinstance(window,ExpiryWindow):raise TypeError("Expected expiry window")
    return window.with_lifetimes(min(window.fresh,_duration(fresh_limit)),min(window.stale,_duration(stale_limit)))

def expiry_renew_if_expired(window,now):
    """Return a renewed window only after the original deadline has passed."""
    now=_aware(now)
    if now<window.created:raise ValueError("Clock precedes creation")
    return window.renew(now) if window.expired(now) else window
