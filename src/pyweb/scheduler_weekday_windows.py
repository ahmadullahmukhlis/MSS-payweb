from dataclasses import dataclass
from datetime import time
@dataclass(frozen=True)
class WeekdayWindow:
    weekdays: frozenset
    start: time
    end: time
    overnight: bool=False
    def __post_init__(self):
        days=frozenset(self.weekdays)
        if not days or any(type(d) is not int or not 0<=d<=6 for d in days): raise ValueError("Invalid weekdays")
        if type(self.overnight) is not bool or self.start.tzinfo is not None or self.end.tzinfo is not None or self.start==self.end:
            raise ValueError("Invalid local window")
        if self.overnight != (self.start>self.end):raise ValueError("Window order does not match overnight policy")
        object.__setattr__(self,"weekdays",days)
    def contains(self,instant):
        if instant.utcoffset() is None: raise ValueError("Timezone required")
        day=instant.weekday()
        clock=instant.time()
        if self.overnight:
            return (day in self.weekdays and clock>=self.start) or ((day-1)%7 in self.weekdays and clock<self.end)
        return day in self.weekdays and self.start<=clock<self.end
