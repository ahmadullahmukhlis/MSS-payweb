from datetime import datetime,timezone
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
