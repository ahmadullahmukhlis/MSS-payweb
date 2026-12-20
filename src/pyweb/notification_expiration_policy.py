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
