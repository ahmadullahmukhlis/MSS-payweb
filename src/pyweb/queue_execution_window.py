from datetime import datetime
from dataclasses import dataclass
@dataclass(frozen=True)
class ExecutionWindow:
    earliest: datetime
    deadline: datetime
    def __post_init__(self):
        if any(v.utcoffset() is None for v in (self.earliest,self.deadline)) or self.earliest>=self.deadline: raise ValueError("Invalid window")
    def state(self,now):
        if now.utcoffset() is None: raise ValueError("Timezone required")
        if now<self.earliest: return "waiting"
        if now>=self.deadline: return "expired"
        return "ready"
    def remaining(self,now):
        self.state(now)
        return max(0,(self.deadline-now).total_seconds())
