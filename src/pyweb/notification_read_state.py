from dataclasses import dataclass, replace
from datetime import datetime, timezone, timedelta

@dataclass(frozen=True)
class ReadState:
    created_at: datetime
    read_at: datetime | None = None
    def __post_init__(self):
        if self.created_at.utcoffset() is None or (self.read_at is not None and (self.read_at.utcoffset() is None or self.read_at.astimezone(timezone.utc)<self.created_at.astimezone(timezone.utc))):
            raise ValueError("Invalid notification timestamps")
    @property
    def unread(self):
        return self.read_at is None
    def mark_read(self, now):
        if now.utcoffset() is None or now.astimezone(timezone.utc)<self.created_at.astimezone(timezone.utc):
            raise ValueError("Invalid read timestamp")
        return self if not self.unread else replace(self,read_at=now.astimezone(timezone.utc))
    def mark_unread(self):
        return replace(self,read_at=None)

    @property
    def read_latency_seconds(self):
        """Elapsed absolute seconds, independent of local time-zone transitions."""
        if self.unread:
            return None
        return (self.read_at.astimezone(timezone.utc) - self.created_at.astimezone(timezone.utc)).total_seconds()

    def is_read(self):
        return not self.unread

    def age_seconds(self,now):
        if now.utcoffset() is None: raise ValueError('Timezone required')
        return max(0,(now.astimezone(timezone.utc)-self.created_at.astimezone(timezone.utc)).total_seconds())

    def unread_seconds(self,now):
        return self.age_seconds(now) if self.unread else self.read_latency_seconds

    def read_before(self,deadline):
        if deadline.utcoffset() is None: raise ValueError('Timezone required')
        return not self.unread and self.read_at.astimezone(timezone.utc)<=deadline.astimezone(timezone.utc)

    def overdue(self,now,maximum):
        if not isinstance(maximum,timedelta) or maximum<timedelta(0): raise ValueError('Invalid unread threshold')
        return self.unread and self.age_seconds(now)>=maximum.total_seconds()

    def as_dict(self):
        return {'created_at':self.created_at.astimezone(timezone.utc).isoformat(),'read_at':None if self.unread else self.read_at.astimezone(timezone.utc).isoformat()}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={'created_at','read_at'} or not isinstance(value['created_at'],str) or len(value['created_at'])>64 or (value['read_at'] is not None and (not isinstance(value['read_at'],str) or len(value['read_at'])>64)): raise ValueError('Invalid read state')
        return cls(datetime.fromisoformat(value['created_at']),None if value['read_at'] is None else datetime.fromisoformat(value['read_at']))

    def merge(self,other):
        if not isinstance(other,ReadState) or self.created_at.astimezone(timezone.utc)!=other.created_at.astimezone(timezone.utc): raise ValueError('Different notifications')
        if self.unread: return other
        if other.unread: return self
        return self if self.read_at.astimezone(timezone.utc)<=other.read_at.astimezone(timezone.utc) else other

    def read_state(self,now):
        if now.utcoffset() is None: raise ValueError('Timezone required')
        return 'waiting' if now.astimezone(timezone.utc)<self.created_at.astimezone(timezone.utc) else 'unread' if self.unread or self.read_at.astimezone(timezone.utc)>now.astimezone(timezone.utc) else 'read'

    def summary(self,now):
        return {'state':self.read_state(now),'age_seconds':self.age_seconds(now),'read_latency_seconds':self.read_latency_seconds}
