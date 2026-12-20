from dataclasses import dataclass
from datetime import time
@dataclass(frozen=True)
class WeekdayWindow:
    weekdays: frozenset
    start: time
    end: time
    def __post_init__(self):
        days=frozenset(self.weekdays)
        if not days or any(type(d) is not int or not 0<=d<=6 for d in days): raise ValueError("Invalid weekdays")
        if self.start.tzinfo is not None or self.end.tzinfo is not None or self.start>=self.end: raise ValueError("Expected same-day local window")
        object.__setattr__(self,"weekdays",days)
    def contains(self,instant):
        if instant.utcoffset() is None: raise ValueError("Timezone required")
        return instant.weekday() in self.weekdays and self.start<=instant.time()<self.end
