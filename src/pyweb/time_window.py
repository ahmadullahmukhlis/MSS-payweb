from dataclasses import dataclass
from datetime import datetime, timezone
@dataclass(frozen=True)
class TimeWindow:
    start: datetime
    end: datetime
    def __post_init__(self):
        if any(v.utcoffset() is None for v in (self.start,self.end)): raise ValueError("Timezone required")
        object.__setattr__(self,'start',self.start.astimezone(timezone.utc))
        object.__setattr__(self,'end',self.end.astimezone(timezone.utc))
        if self.end<=self.start: raise ValueError("Invalid interval")
    def contains(self, instant):
        if instant.utcoffset() is None: raise ValueError("Timezone required")
        return self.start<=instant<self.end
    def overlaps(self, other): return self.start<other.end and other.start<self.end
    def intersection(self, other):
        return TimeWindow(max(self.start,other.start),min(self.end,other.end)) if self.overlaps(other) else None
    @property
    def seconds(self): return (self.end-self.start).total_seconds()
