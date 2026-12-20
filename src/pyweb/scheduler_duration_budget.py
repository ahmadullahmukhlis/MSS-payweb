from dataclasses import dataclass
from datetime import timedelta

@dataclass(frozen=True)
class DurationBudget:
    maximum: timedelta
    def __post_init__(self):
        if not isinstance(self.maximum,timedelta) or self.maximum<=timedelta(0):
            raise ValueError("Invalid duration budget")
    def remaining(self,elapsed):
        if not isinstance(elapsed,timedelta) or elapsed<timedelta(0):
            raise ValueError("Invalid elapsed duration")
        return max(timedelta(0),self.maximum-elapsed)
    def exhausted(self,elapsed):
        return self.remaining(elapsed)==timedelta(0)
    def allows(self,elapsed,estimate):
        if not isinstance(estimate,timedelta) or estimate<timedelta(0):
            raise ValueError("Invalid estimate")
        return not self.exhausted(elapsed) and estimate<=self.remaining(elapsed)

    def deadline(self,started):
        from datetime import datetime,timezone
        if not isinstance(started,datetime) or started.utcoffset() is None:raise ValueError("Aware start required")
        return started.astimezone(timezone.utc)+self.maximum

    def remaining_at(self,started,now):
        from datetime import datetime,timezone
        deadline=self.deadline(started)
        if not isinstance(now,datetime) or now.utcoffset() is None:raise ValueError("Aware instant required")
        instant=now.astimezone(timezone.utc)
        if instant<started.astimezone(timezone.utc):raise ValueError("Instant precedes start")
        return max(timedelta(0),deadline-instant)
