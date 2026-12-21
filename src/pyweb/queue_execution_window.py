from datetime import datetime,timezone,timedelta
from dataclasses import dataclass
@dataclass(frozen=True)
class ExecutionWindow:
    earliest: datetime
    deadline: datetime
    def __post_init__(self):
        if any(v.utcoffset() is None for v in (self.earliest,self.deadline)) or self.earliest.astimezone(timezone.utc)>=self.deadline.astimezone(timezone.utc): raise ValueError("Invalid window")
    def state(self,now):
        if now.utcoffset() is None: raise ValueError("Timezone required")
        now=now.astimezone(timezone.utc)
        if now<self.earliest.astimezone(timezone.utc): return "waiting"
        if now>=self.deadline.astimezone(timezone.utc): return "expired"
        return "ready"
    def remaining(self,now):
        self.state(now)
        return max(0,(self.deadline.astimezone(timezone.utc)-now.astimezone(timezone.utc)).total_seconds())

    def duration(self):
        return self.deadline.astimezone(timezone.utc)-self.earliest.astimezone(timezone.utc)

    def wait_seconds(self,now):
        self.state(now)
        return max(0,(self.earliest.astimezone(timezone.utc)-now.astimezone(timezone.utc)).total_seconds())

    def ready(self,now):
        return self.state(now)=='ready'

    def expired(self,now):
        return self.state(now)=='expired'

    def fits(self,now,estimate):
        if not isinstance(estimate,timedelta) or estimate<timedelta(0): raise ValueError('Invalid estimate')
        return self.ready(now) and estimate.total_seconds()<=self.remaining(now)

    def shift(self,delta):
        if not isinstance(delta,timedelta): raise TypeError('Expected timedelta')
        return ExecutionWindow(self.earliest.astimezone(timezone.utc)+delta,self.deadline.astimezone(timezone.utc)+delta)

    def intersection(self,other):
        if not isinstance(other,ExecutionWindow): raise TypeError('Expected window')
        a=max(self.earliest.astimezone(timezone.utc),other.earliest.astimezone(timezone.utc));b=min(self.deadline.astimezone(timezone.utc),other.deadline.astimezone(timezone.utc))
        return ExecutionWindow(a,b) if a<b else None

    def as_dict(self):
        return {'earliest':self.earliest.astimezone(timezone.utc).isoformat(),'deadline':self.deadline.astimezone(timezone.utc).isoformat()}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={'earliest','deadline'} or any(not isinstance(v,str) or len(v)>64 for v in value.values()): raise ValueError('Invalid window document')
        return cls(**{k:datetime.fromisoformat(v) for k,v in value.items()})

    def plan(self,now):
        return {'state':self.state(now),'wait_seconds':self.wait_seconds(now),'remaining_seconds':self.remaining(now)}
