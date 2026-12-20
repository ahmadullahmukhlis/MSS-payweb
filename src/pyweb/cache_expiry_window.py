from dataclasses import dataclass
from datetime import datetime,timedelta,timezone
@dataclass(frozen=True)
class ExpiryWindow:
    created:datetime
    fresh:timedelta
    stale:timedelta
    def __post_init__(self):
        if self.created.utcoffset() is None or self.fresh<timedelta(0) or self.stale<timedelta(0): raise ValueError("Invalid expiry")
    def state(self,now):
        if now.utcoffset() is None: raise ValueError("Timezone required")
        elapsed=now.astimezone(timezone.utc)-self.created.astimezone(timezone.utc)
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
        if now.utcoffset() is None:raise ValueError("Timezone required")
        return max(timedelta(0),self.fresh_until-now.astimezone(timezone.utc))
