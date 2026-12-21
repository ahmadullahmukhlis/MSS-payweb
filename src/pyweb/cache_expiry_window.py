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

    def stale_remaining(self,now):
        if now.utcoffset() is None: raise ValueError('Timezone required')
        return max(timedelta(0),self.expires_at-max(self.fresh_until,now.astimezone(timezone.utc)))

    def remaining(self,now):
        if now.utcoffset() is None: raise ValueError('Timezone required')
        return max(timedelta(0),self.expires_at-now.astimezone(timezone.utc))

    def is_fresh(self,now):
        return self.state(now)=='fresh'

    def is_stale(self,now):
        return self.state(now)=='stale'

    def expired(self,now):
        return self.state(now)=='expired'

    def renew(self,now):
        if not isinstance(now,datetime) or now.utcoffset() is None or now.astimezone(timezone.utc)<self.created.astimezone(timezone.utc): raise ValueError('Invalid renewal')
        return ExpiryWindow(now.astimezone(timezone.utc),self.fresh,self.stale)

    def with_lifetimes(self,fresh,stale):
        return ExpiryWindow(self.created,fresh,stale)

    def as_dict(self):
        return {'created':self.created.astimezone(timezone.utc).isoformat(),'fresh_us':self.fresh//timedelta(microseconds=1),'stale_us':self.stale//timedelta(microseconds=1)}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={'created','fresh_us','stale_us'} or not isinstance(value['created'],str) or len(value['created'])>64 or any(type(value[k]) is not int or not 0<=value[k]<=10**18 for k in ('fresh_us','stale_us')): raise ValueError('Invalid expiry document')
        return cls(datetime.fromisoformat(value['created']),timedelta(microseconds=value['fresh_us']),timedelta(microseconds=value['stale_us']))

    def read_policy(self,now,*,allow_stale=True):
        if type(allow_stale) is not bool: raise TypeError('Expected boolean')
        state=self.state(now)
        return {'state':state,'serve':state=='fresh' or state=='stale' and allow_stale,'refresh':state!='fresh'}
