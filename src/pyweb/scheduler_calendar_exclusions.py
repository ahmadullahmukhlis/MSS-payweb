"""Timezone-aware schedule exclusions."""
from datetime import datetime,timezone
from zoneinfo import ZoneInfo

class CalendarGuard:
    def __init__(self,callback,*,zone="UTC",weekdays=range(7),excluded=(),clock=None):
        self.callback=callback
        self.zone=ZoneInfo(zone)
        self.days=frozenset(weekdays)
        if any(type(x) is not int or not 0<=x<=6 for x in self.days): raise ValueError("Invalid weekday")
        self.excluded=frozenset(excluded)
        self.clock=clock or (lambda:datetime.now(timezone.utc))
    def permits(self,now):
        if now.tzinfo is None or now.utcoffset() is None: raise ValueError("Aware datetime required")
        local=now.astimezone(self.zone)
        return local.weekday() in self.days and local.date() not in self.excluded
    def __call__(self):
        if self.permits(self.clock()): return self.callback()
        return None
