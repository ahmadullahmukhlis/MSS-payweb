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
