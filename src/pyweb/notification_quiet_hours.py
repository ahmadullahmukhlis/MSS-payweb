from dataclasses import dataclass
from datetime import time,datetime
from zoneinfo import ZoneInfo

@dataclass(frozen=True)
class QuietHours:
    start: time
    end: time
    timezone: str
    def __post_init__(self):
        if self.start.tzinfo is not None or self.end.tzinfo is not None or self.start==self.end:
            raise ValueError("Invalid quiet hours")
        ZoneInfo(self.timezone)
    def is_quiet(self,instant):
        if instant.utcoffset() is None: raise ValueError("Timezone required")
        local=instant.astimezone(ZoneInfo(self.timezone)).time()
        if self.start<self.end: return self.start<=local<self.end
        return local>=self.start or local<self.end

    def next_available(self,instant):
        from datetime import timedelta,timezone
        if instant.utcoffset() is None:raise ValueError("Timezone required")
        if not self.is_quiet(instant):return instant
        # Search actual UTC instants, avoiding nonexistent local clock readings.
        cursor=instant.astimezone(timezone.utc)
        for _ in range(2881):
            cursor+=timedelta(minutes=1)
            if not self.is_quiet(cursor):return cursor
        raise RuntimeError("No available delivery time within search budget")


def quiet_hours_document(policy):
    if not isinstance(policy,QuietHours): raise TypeError('Expected quiet hours')
    return {'start':policy.start.isoformat(),'end':policy.end.isoformat(),'timezone':policy.timezone}


def quiet_hours_from_document(row):
    if not isinstance(row,dict) or set(row)!={'start','end','timezone'} or any(not isinstance(v,str) for v in row.values()): raise ValueError('Invalid policy')
    return QuietHours(time.fromisoformat(row['start']),time.fromisoformat(row['end']),row['timezone'])


def quiet_duration(policy):
    from datetime import date,timedelta
    if not isinstance(policy,QuietHours): raise TypeError('Expected quiet hours')
    a=datetime.combine(date(2000,1,1),policy.start);b=datetime.combine(date(2000,1,1),policy.end)
    return (b-a+(timedelta(days=1) if b<a else timedelta())).total_seconds()


def quiet_hours_delay(policy,instant):
    from datetime import timezone
    return (policy.next_available(instant).astimezone(timezone.utc)-instant.astimezone(timezone.utc)).total_seconds()


def quiet_delivery_deadline(policy,instant,deadline):
    from datetime import timezone
    if deadline.utcoffset() is None: raise ValueError('Timezone required')
    next_time=policy.next_available(instant)
    return next_time if next_time.astimezone(timezone.utc)<deadline.astimezone(timezone.utc) else None


def quiet_delivery_plan(policy,instant,*,deadline=None):
    next_time=policy.next_available(instant) if deadline is None else quiet_delivery_deadline(policy,instant,deadline)
    return {'state':'expired' if next_time is None else 'deferred' if policy.is_quiet(instant) else 'ready','deliver_at':next_time}


def quiet_hours_batch(policy,instants,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid maximum')
    rows=tuple(islice(instants,maximum+1))
    if len(rows)>maximum: raise ValueError('Too many instants')
    return tuple(quiet_delivery_plan(policy,v) for v in rows)


def quiet_hours_with_zone(policy,zone):
    return QuietHours(policy.start,policy.end,zone)


def quiet_hours_filter(policy,instants,*,quiet=True,maximum=1000):
    from itertools import islice
    if type(quiet) is not bool or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid policy')
    rows=tuple(islice(instants,maximum+1))
    if len(rows)>maximum: raise ValueError('Too many instants')
    return tuple(v for v in rows if policy.is_quiet(v) is quiet)


def deliver_outside_quiet_hours(policy,instant,send,*,defer,deadline=None):
    from .orm_tools import sync_call
    if not callable(send) or not callable(defer): raise TypeError('Expected callbacks')
    plan=quiet_delivery_plan(policy,instant,deadline=deadline)
    if plan['state']=='ready': return sync_call(send)
    if plan['state']=='deferred': return sync_call(defer,plan['deliver_at'])
    return None
