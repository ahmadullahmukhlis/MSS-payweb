"""Timezone-aware schedule exclusions."""
from datetime import datetime,date,timezone
from zoneinfo import ZoneInfo
from itertools import islice
def _dates(values):
    rows=list(islice(values,3661))
    if len(rows)>3660 or any(type(v) is not date for v in rows): raise ValueError("Invalid calendar dates")
    return frozenset(rows)
class CalendarGuard:
    def __init__(self,callback,*,zone="UTC",weekdays=range(7),excluded=(),included=(),clock=None):
        if not callable(callback) or (clock is not None and not callable(clock)): raise TypeError("Calendar callbacks required")
        self.callback=callback
        self.zone=ZoneInfo(zone)
        days=list(islice(weekdays,8))
        if len(days)>7 or any(type(x) is not int or not 0<=x<=6 for x in days): raise ValueError("Invalid weekday")
        self.days=frozenset(days)
        self.excluded=_dates(excluded)
        self.included=_dates(included)
        self.clock=clock or (lambda:datetime.now(timezone.utc))
    def permits(self,now):
        if not isinstance(now,datetime) or now.tzinfo is None or now.utcoffset() is None: raise ValueError("Aware datetime required")
        local=now.astimezone(self.zone)
        return local.date() not in self.excluded and (local.weekday() in self.days or local.date() in self.included)
    def __call__(self):
        if self.permits(self.clock()): return self.callback()
        return None


    def local_date(self,now):
        if not isinstance(now,datetime) or now.utcoffset() is None:raise ValueError("Aware datetime required")
        return now.astimezone(self.zone).date()

    def permits_date(self,day):
        from datetime import date
        if type(day) is not date:raise ValueError("Expected calendar date")
        return day not in self.excluded and (day.weekday() in self.days or day in self.included)

    def denial_reasons(self,now):
        day=self.local_date(now)
        return tuple(reason for condition,reason in ((day.weekday() not in self.days and day not in self.included,"weekday"),(day in self.excluded,"excluded_date")) if condition)

    def next_permitted_date(self,day,*,maximum=366):
        from datetime import timedelta,date
        if type(day) is not date or type(maximum) is not int or not 1<=maximum<=3660:raise ValueError("Invalid search")
        for offset in range(1,maximum+1):
            candidate=day+timedelta(days=offset)
            if self.permits_date(candidate):return candidate
        return None

    def previous_permitted_date(self,day,*,maximum=366):
        from datetime import timedelta,date
        if type(day) is not date or type(maximum) is not int or not 1<=maximum<=3660:raise ValueError("Invalid search")
        for offset in range(1,maximum+1):
            candidate=day-timedelta(days=offset)
            if self.permits_date(candidate):return candidate
        return None

    def permitted_dates(self,start,end):
        from datetime import timedelta,date
        if type(start) is not date or type(end) is not date or not 0<=(end-start).days<=3660:raise ValueError("Invalid range")
        return tuple(start+timedelta(days=i) for i in range((end-start).days+1) if self.permits_date(start+timedelta(days=i)))

    def excluded_dates(self,start,end):
        from datetime import date
        if type(start) is not date or type(end) is not date or start>end:raise ValueError("Invalid range")
        return tuple(sorted(d for d in self.excluded if start<=d<=end))

    def with_exclusions(self,days):
        from datetime import date
        days=_dates(days)
        if any(type(day) is not date for day in days):raise ValueError("Invalid excluded date")
        return CalendarGuard(self.callback,zone=self.zone.key,weekdays=self.days,excluded=self.excluded.union(days),included=self.included,clock=self.clock)

    def with_weekdays(self,weekdays):
        return CalendarGuard(self.callback,zone=self.zone.key,weekdays=weekdays,excluded=self.excluded,included=self.included,clock=self.clock)

    def describe(self):
        return {"timezone":self.zone.key,"weekdays":sorted(self.days),"excluded":[d.isoformat() for d in sorted(self.excluded)]}

    def with_inclusions(self,days):
        return CalendarGuard(self.callback,zone=self.zone.key,weekdays=self.days,excluded=self.excluded,included=self.included|_dates(days),clock=self.clock)

    def without_exclusions(self,days):
        return CalendarGuard(self.callback,zone=self.zone.key,weekdays=self.days,excluded=self.excluded-_dates(days),included=self.included,clock=self.clock)

    def without_inclusions(self,days):
        return CalendarGuard(self.callback,zone=self.zone.key,weekdays=self.days,excluded=self.excluded,included=self.included-_dates(days),clock=self.clock)

    def with_zone(self,zone):
        return CalendarGuard(self.callback,zone=zone,weekdays=self.days,excluded=self.excluded,included=self.included,clock=self.clock)

    def with_clock(self,clock):
        return CalendarGuard(self.callback,zone=self.zone.key,weekdays=self.days,excluded=self.excluded,included=self.included,clock=clock)

    def with_callback(self,callback):
        return CalendarGuard(callback,zone=self.zone.key,weekdays=self.days,excluded=self.excluded,included=self.included,clock=self.clock)

    def denied_dates(self,start,end):
        from datetime import timedelta
        if type(start) is not date or type(end) is not date or not 0<=(end-start).days<=3660: raise ValueError('Invalid range')
        return tuple(d for i in range((end-start).days+1) if not self.permits_date(d:=start+timedelta(days=i)))

    def count_permitted(self,start,end):
        return len(self.permitted_dates(start,end))

    def decision(self,now):
        day=self.local_date(now)
        return {'date':day.isoformat(),'allowed':self.permits(now),'reasons':self.denial_reasons(now)}

    def run_at(self,now):
        from .orm_tools import sync_call
        return sync_call(self.callback) if self.permits(now) else None

def calendar_first_permitted(guard,start,end):
    rows=guard.permitted_dates(start,end)
    return rows[0] if rows else None

def calendar_last_permitted(guard,start,end):
    rows=guard.permitted_dates(start,end)
    return rows[-1] if rows else None

def calendar_date_plan(guard,start,end):
    from datetime import timedelta
    guard.permitted_dates(start,end)
    return tuple({'date':day,'allowed':guard.permits_date(day)} for i in range((end-start).days+1) for day in [start+timedelta(days=i)])

def calendar_count_denied(guard,start,end):
    return len(guard.denied_dates(start,end))

def calendar_common_dates(guards,start,end):
    rows=tuple(islice(guards,33))
    if not rows or len(rows)>32 or any(not isinstance(v,CalendarGuard) for v in rows): raise ValueError('Invalid calendar inventory')
    return tuple(day for day in rows[0].permitted_dates(start,end) if all(v.permits_date(day) for v in rows[1:]))

def calendar_any_dates(guards,start,end):
    rows=tuple(islice(guards,33))
    if not rows or len(rows)>32 or any(not isinstance(v,CalendarGuard) for v in rows): raise ValueError('Invalid calendar inventory')
    return tuple(sorted({day for v in rows for day in v.permitted_dates(start,end)}))

def calendar_date_batches(guard,start,end,*,batch_size=30):
    if type(batch_size) is not int or not 1<=batch_size<=366: raise ValueError('Invalid batch size')
    rows=guard.permitted_dates(start,end)
    return tuple(rows[i:i+batch_size] for i in range(0,len(rows),batch_size))

def calendar_require_permitted(guard,day):
    if not guard.permits_date(day): raise ValueError('Calendar date denied')
    return day

def calendar_plan_difference(before,after,start,end):
    a,b=map(set,(before.permitted_dates(start,end),after.permitted_dates(start,end)))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b))}

def calendar_plan_report(guard,start,end):
    rows=calendar_date_plan(guard,start,end)
    return {'total':len(rows),'permitted':sum(v['allowed'] for v in rows),'denied':sum(not v['allowed'] for v in rows)}

def calendar_policy_document(guard):
    if not isinstance(guard,CalendarGuard):raise TypeError('Expected calendar')
    return {'zone':guard.zone.key,'weekdays':sorted(guard.days),'excluded':[d.isoformat() for d in sorted(guard.excluded)],'included':[d.isoformat() for d in sorted(guard.included)]}

def calendar_policy_restore(document,callback,*,clock=None):
    if not isinstance(document,dict) or set(document)!={'zone','weekdays','excluded','included'} or any(not isinstance(document[k],(list,tuple)) or len(document[k])>3660 for k in ('excluded','included')):raise ValueError('Invalid calendar document')
    return CalendarGuard(callback,zone=document['zone'],weekdays=document['weekdays'],excluded=[date.fromisoformat(v) for v in document['excluded']],included=[date.fromisoformat(v) for v in document['included']],clock=clock)

def calendar_policy_digest(guard):
    import hashlib,json
    return hashlib.sha256(json.dumps(calendar_policy_document(guard),sort_keys=True).encode()).hexdigest()

def calendar_policy_verify(document,digest,callback):
    import hmac
    guard=calendar_policy_restore(document,callback)
    if not isinstance(digest,str) or not hmac.compare_digest(calendar_policy_digest(guard),digest):raise ValueError('Calendar mismatch')
    return guard

def calendar_policy_changes(before,after):
    a,b=map(calendar_policy_document,(before,after))
    return {k:(a[k],b[k]) for k in a if a[k]!=b[k]}

def calendar_policy_restrict_range(before,after,start,end):
    row=calendar_plan_difference(before,after,start,end)
    if row['added']:raise ValueError('Calendar permissions expanded')
    return row

def calendar_policy_require_count(guard,start,end,minimum):
    if type(minimum) is not int or minimum<0:raise ValueError('Invalid minimum')
    rows=guard.permitted_dates(start,end)
    if len(rows)<minimum:raise RuntimeError('Insufficient calendar dates')
    return rows

def calendar_policy_intersection_report(guards,start,end):
    rows=calendar_common_dates(guards,start,end)
    return {'count':len(rows),'first':rows[0] if rows else None,'last':rows[-1] if rows else None}

def calendar_policy_run_required(guard,instant):
    from .orm_tools import sync_call
    if not guard.permits(instant):raise RuntimeError('Calendar denied')
    return sync_call(guard.callback)

def calendar_policy_next_batch(guard,day,*,count=1,maximum=366):
    if type(count) is not int or not 1<=count<=1000 or type(maximum) is not int or not 1<=maximum<=3660:raise ValueError('Invalid search')
    from datetime import timedelta
    return guard.permitted_dates(day,day+timedelta(days=maximum))[:count]


async def calendar_policy_run_async(guard,instant):
    """Run a permitted calendar callback and await its result if needed."""
    from inspect import isawaitable
    if not isinstance(guard,CalendarGuard):raise TypeError("Expected calendar guard")
    if not guard.permits(instant):raise RuntimeError("Calendar denied")
    result=guard.callback()
    return await result if isawaitable(result) else result


def calendar_async_task(guard):
    """Build a scheduled task that evaluates its clock once per invocation."""
    from inspect import isawaitable
    if not isinstance(guard,CalendarGuard):raise TypeError("Expected calendar guard")
    async def run():
        instant=guard.clock()
        if isawaitable(instant):instant=await instant
        if not guard.permits(instant):return None
        return await calendar_policy_run_async(guard,instant)
    return run
