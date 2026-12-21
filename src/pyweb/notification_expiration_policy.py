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

    def active(self,now):
        if now.utcoffset() is None: raise ValueError('Timezone required')
        return self.created_at.astimezone(timezone.utc)<=now.astimezone(timezone.utc)<self.expires_at

    def age(self,now):
        if now.utcoffset() is None: raise ValueError('Timezone required')
        return max(timedelta(0),now.astimezone(timezone.utc)-self.created_at.astimezone(timezone.utc))

    def can_deliver(self,now,estimate=timedelta(0)):
        if not isinstance(estimate,timedelta) or estimate<timedelta(0): raise ValueError('Invalid delivery estimate')
        return self.active(now) and now.astimezone(timezone.utc)+estimate<self.expires_at

    def renew(self,now):
        if now.utcoffset() is None or now.astimezone(timezone.utc)<self.created_at.astimezone(timezone.utc): raise ValueError('Invalid renewal')
        return NotificationExpiry(now.astimezone(timezone.utc),self.ttl)

    def with_ttl(self,ttl):
        return NotificationExpiry(self.created_at,ttl)

    def extend(self,delta):
        if not isinstance(delta,timedelta) or delta<timedelta(0): raise ValueError('Invalid extension')
        return self.with_ttl(self.ttl+delta)

    def limit(self,deadline):
        if deadline.utcoffset() is None: raise ValueError('Timezone required')
        return NotificationExpiry.until(self.created_at,min(self.expires_at,deadline.astimezone(timezone.utc)))

    def as_dict(self):
        return {'created_at':self.created_at.astimezone(timezone.utc).isoformat(),'expires_at':self.expires_at.isoformat()}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={'created_at','expires_at'} or any(not isinstance(v,str) or len(v)>64 for v in value.values()): raise ValueError('Invalid expiry document')
        return cls.until(datetime.fromisoformat(value['created_at']),datetime.fromisoformat(value['expires_at']))

    def delivery_state(self,now):
        if now.utcoffset() is None: raise ValueError('Timezone required')
        return 'waiting' if now.astimezone(timezone.utc)<self.created_at.astimezone(timezone.utc) else 'expired' if self.expired(now) else 'active'
