from dataclasses import dataclass
from datetime import time,datetime,timedelta,timezone
from zoneinfo import ZoneInfo

def _next_open(active,instant,clocks,maximum_minutes):
    """Search valid wall boundaries plus UTC samples.

    Both folds of ambiguous wall times are considered; nonexistent times
    are discarded. Minute sampling remains a fallback for offset jumps;
    exact transition instants are resolved within sampled offset changes.
    """
    if not isinstance(instant,datetime) or instant.utcoffset() is None:raise ValueError("Aware clock required")
    origin=instant.astimezone(timezone.utc)
    if not active(origin):return origin
    end=origin+timedelta(minutes=maximum_minutes)
    candidates=set()
    zones={}
    for name,times in clocks:
        zone=ZoneInfo(name);zones[name]=zone
        day=origin.astimezone(zone).date()-timedelta(days=1)
        last=end.astimezone(zone).date()+timedelta(days=1)
        while day<=last:
            for clock in set(times):
                wall=datetime.combine(day,clock)
                for fold in (0,1):
                    utc=wall.replace(tzinfo=zone,fold=fold).astimezone(timezone.utc)
                    if origin<utc<=end and utc.astimezone(zone).replace(tzinfo=None)==wall:
                        candidates.add(utc)
            day+=timedelta(days=1)
    # UTC minute samples retain the existing bounded fallback. Resolve
    # offset jumps to the first microsecond of the changed offset.
    ordered=sorted(candidates);index=0
    prev=origin
    while prev<end:
        nxt=min(end,prev+timedelta(minutes=1))
        checks=[]
        while index<len(ordered) and ordered[index]<=nxt:
            checks.append(ordered[index]);index+=1
        for zone in zones.values():
            old=prev.astimezone(zone).utcoffset()
            if old!=nxt.astimezone(zone).utcoffset():
                lo,hi=prev,nxt
                while hi-lo>timedelta(microseconds=1):
                    mid=lo+(hi-lo)//2
                    if mid.astimezone(zone).utcoffset()==old:lo=mid
                    else:hi=mid
                checks.append(hi)
        checks.append(nxt)
        for candidate in sorted(set(checks)):
            if not active(candidate):return candidate
        prev=nxt
    return None


@dataclass(frozen=True)
class QuietHours:
    start: time
    end: time
    timezone: str
    def __post_init__(self):
        if not isinstance(self.start,time) or not isinstance(self.end,time) or self.start.tzinfo is not None or self.end.tzinfo is not None or self.start==self.end:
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
        candidate=_next_open(self.is_quiet,instant,[(self.timezone,(self.start,self.end))],2880)
        if candidate is None:raise RuntimeError("No available delivery time within search budget")
        return candidate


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

def quiet_policy_inventory(policies):
    if not isinstance(policies,dict) or len(policies)>1000 or any(not isinstance(k,str) or not k or not isinstance(v,QuietHours) for k,v in policies.items()): raise ValueError("Invalid recipient policies")
    return dict(policies)

def quiet_policy_documents(policies):
    return {k:quiet_hours_document(v) for k,v in quiet_policy_inventory(policies).items()}

def quiet_policy_from_documents(documents):
    if not isinstance(documents,dict) or len(documents)>1000: raise ValueError("Invalid documents")
    return quiet_policy_inventory({k:quiet_hours_from_document(v) for k,v in documents.items()})

def quiet_recipient_plans(policies,instant,*,deadlines=None):
    rows=quiet_policy_inventory(policies)
    if not isinstance(instant,datetime) or instant.utcoffset() is None: raise ValueError("Timezone required")
    if deadlines is None: deadlines={}
    if not isinstance(deadlines,dict) or not set(deadlines)<=rows.keys() or any(not isinstance(v,datetime) or v.utcoffset() is None for v in deadlines.values()): raise ValueError("Invalid deadlines")
    return {k:quiet_delivery_plan(v,instant,deadline=deadlines.get(k)) for k,v in rows.items()}

def quiet_recipient_summary(policies,instant,*,deadlines=None):
    from collections import Counter
    return dict(Counter(v["state"] for v in quiet_recipient_plans(policies,instant,deadlines=deadlines).values()))

def quiet_ready_recipients(policies,instant,*,deadlines=None):
    return tuple(k for k,v in quiet_recipient_plans(policies,instant,deadlines=deadlines).items() if v["state"]=="ready")

def quiet_deferred_recipients(policies,instant,*,deadlines=None):
    return {k:v["deliver_at"] for k,v in quiet_recipient_plans(policies,instant,deadlines=deadlines).items() if v["state"]=="deferred"}

def quiet_expired_recipients(policies,instant,*,deadlines=None):
    return tuple(k for k,v in quiet_recipient_plans(policies,instant,deadlines=deadlines).items() if v["state"]=="expired")

def quiet_next_delivery(policies,instant,*,deadlines=None):
    from datetime import timezone
    times=quiet_deferred_recipients(policies,instant,deadlines=deadlines).values()
    return min((v.astimezone(timezone.utc) for v in times),default=None)

def quiet_dispatch_plan(policies,instant,send,defer,*,deadlines=None):
    from .orm_tools import sync_call
    if not callable(send) or not callable(defer): raise TypeError("Expected callbacks")
    plans=quiet_recipient_plans(policies,instant,deadlines=deadlines);results={}
    for key,row in plans.items():
        if row["state"]=="ready": results[key]=sync_call(send,key)
        elif row["state"]=="deferred": results[key]=sync_call(defer,key,row["deliver_at"])
    return {"results":results,"expired":tuple(k for k,v in plans.items() if v["state"]=="expired")}

def quiet_weekday_policy(policies,zone):
    ZoneInfo(zone)
    if not isinstance(policies,dict) or any(type(k) is not int or not 0<=k<=6 or not isinstance(v,QuietHours) or v.timezone!=zone for k,v in policies.items()):raise ValueError("Invalid weekday policy")
    return {"zone":zone,"policies":dict(policies)}

def quiet_weekday_active(policy,instant):
    from datetime import timedelta
    policy=quiet_weekday_policy(**policy)
    if instant.utcoffset() is None:raise ValueError("Timezone required")
    local=instant.astimezone(ZoneInfo(policy["zone"]));today=policy["policies"].get(local.weekday());yesterday=policy["policies"].get((local.weekday()-1)%7);t=local.time()
    return bool(today and ((today.start<=t<today.end) if today.start<today.end else t>=today.start) or yesterday and yesterday.start>yesterday.end and t<yesterday.end)

def quiet_weekday_next(policy,instant):
    from datetime import timedelta,timezone
    if not quiet_weekday_active(policy,instant):return instant
    policy=quiet_weekday_policy(**policy)
    clocks=tuple(t for p in policy["policies"].values() for t in (p.start,p.end))
    candidate=_next_open(lambda v:quiet_weekday_active(policy,v),instant,[(policy["zone"],clocks)],10080)
    if candidate is None:raise RuntimeError("No availability within a week")
    return candidate

def quiet_weekday_plan(policy,instant,*,deadline=None):
    if deadline is not None and deadline.utcoffset() is None:raise ValueError("Timezone required")
    candidate=quiet_weekday_next(policy,instant)
    if deadline is not None and candidate.astimezone(timezone.utc)>=deadline.astimezone(timezone.utc):return {"state":"expired","deliver_at":None}
    return {"state":"deferred" if quiet_weekday_active(policy,instant) else "ready","deliver_at":candidate}

def quiet_weekday_document(policy):
    policy=quiet_weekday_policy(**policy)
    return {"zone":policy["zone"],"policies":{str(k):quiet_hours_document(v) for k,v in policy["policies"].items()}}

def quiet_weekday_load(document):
    if not isinstance(document,dict) or set(document)!={"zone","policies"} or not isinstance(document["policies"],dict) or any(k not in "0123456" or len(k)!=1 for k in document["policies"]):raise ValueError("Invalid document")
    return quiet_weekday_policy({int(k):quiet_hours_from_document(v) for k,v in document["policies"].items()},document["zone"])

def quiet_weekday_changes(previous,current):
    a,b=map(quiet_weekday_document,(previous,current))
    return {"zone_changed":a["zone"]!=b["zone"],"days_changed":tuple(k for k in range(7) if a["policies"].get(str(k))!=b["policies"].get(str(k)))}

def quiet_weekday_dispatch(policy,instant,send,defer,*,deadline=None):
    from .orm_tools import sync_call
    if not callable(send) or not callable(defer):raise TypeError("Expected callbacks")
    plan=quiet_weekday_plan(policy,instant,deadline=deadline)
    return sync_call(send) if plan["state"]=="ready" else sync_call(defer,plan["deliver_at"]) if plan["state"]=="deferred" else None

def quiet_weekday_batch(policies,instant,*,deadlines=None):
    if not isinstance(policies,dict) or len(policies)>1000:raise ValueError("Invalid inventory")
    deadlines={} if deadlines is None else deadlines
    if not isinstance(deadlines,dict) or not deadlines.keys()<=policies.keys():raise ValueError("Invalid deadlines")
    return {k:quiet_weekday_plan(v,instant,deadline=deadlines.get(k)) for k,v in policies.items()}

def quiet_weekday_report(policies,instant,**options):
    from collections import Counter
    return dict(Counter(v["state"] for v in quiet_weekday_batch(policies,instant,**options).values()))

def quiet_common_available(policies,instant):
    rows=quiet_policy_inventory(policies)
    if not isinstance(instant,datetime) or instant.utcoffset() is None:raise ValueError('Aware clock required')
    return all(not v.is_quiet(instant) for v in rows.values())

def quiet_common_next(policies,instant,*,maximum_minutes=2880):
    from datetime import timezone,timedelta
    rows=quiet_policy_inventory(policies)
    if type(maximum_minutes) is not int or not 0<=maximum_minutes<=2880 or instant.utcoffset() is None:raise ValueError('Invalid search')
    clocks={}
    for policy in rows.values():clocks.setdefault(policy.timezone,set()).update((policy.start,policy.end))
    return _next_open(lambda v:any(p.is_quiet(v) for p in rows.values()),instant,clocks.items(),maximum_minutes)

def quiet_common_plan(policies,instant,*,deadline=None,maximum_minutes=2880):
    target=quiet_common_next(policies,instant,maximum_minutes=maximum_minutes)
    if deadline is not None and deadline.utcoffset() is None:raise ValueError('Aware deadline required')
    if target is None or deadline is not None and target.astimezone(timezone.utc)>=deadline.astimezone(timezone.utc):return {'state':'expired','deliver_at':None}
    return {'state':'ready' if target.astimezone(timezone.utc)==instant.astimezone(timezone.utc) else 'deferred','deliver_at':target}

def quiet_common_dispatch(policies,instant,send,defer,**options):
    from .orm_tools import sync_call
    if not callable(send) or not callable(defer):raise TypeError('Expected callbacks')
    row=quiet_common_plan(policies,instant,**options)
    if row['state']=='ready':return sync_call(send)
    if row['state']=='deferred':return sync_call(defer,row['deliver_at'])
    return None

def quiet_common_require(policies,instant):
    if not quiet_common_available(policies,instant):raise RuntimeError('Delivery quiet hours')
    return instant

def quiet_policy_digest(policies):
    import hashlib,json
    return hashlib.sha256(json.dumps(quiet_policy_documents(policies),sort_keys=True).encode()).hexdigest()

def quiet_policy_verify(policies,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(quiet_policy_digest(policies),digest):raise ValueError('Policy mismatch')
    return quiet_policy_inventory(policies)

def quiet_policy_changes(before,after):
    a,b=map(quiet_policy_documents,(before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def quiet_common_report(policies,instant,**options):
    rows=quiet_policy_inventory(policies)
    return {**quiet_common_plan(rows,instant,**options),'quiet':tuple(k for k,v in rows.items() if v.is_quiet(instant))}

def quiet_common_delay(policies,instant,**options):
    from datetime import timezone
    target=quiet_common_next(policies,instant,**options)
    return None if target is None else (target-instant.astimezone(timezone.utc)).total_seconds()


async def async_quiet_delivery_dispatch(policy,instant,send,defer,*,deadline=None):
    """Dispatch only when policy permits, otherwise defer or expire."""
    from inspect import isawaitable
    if not callable(send) or not callable(defer):
        raise TypeError("Expected delivery callbacks")
    row=quiet_delivery_plan(policy,instant,deadline=deadline)
    if row["state"]=="expired":return {"state":"expired","deliver_at":None}
    result=send() if row["state"]=="ready" else defer(row["deliver_at"])
    if isawaitable(result):result=await result
    return {**row,"result":result}
