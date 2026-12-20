from dataclasses import dataclass
from datetime import time,datetime
from zoneinfo import ZoneInfo

@dataclass(frozen=True)
class QuietHours:
    start: time
    end: time
    timezone: str
    def __post_init__(self):
        if self.start.tzinfo is not None or self.end.tzinfo is not None or self.start==self.end:
            raise ValueError("Invalid quiet hours")
        ZoneInfo(self.timezone)
    def is_quiet(self,instant):
        if instant.utcoffset() is None: raise ValueError("Timezone required")
        local=instant.astimezone(ZoneInfo(self.timezone)).time()
        if self.start<self.end: return self.start<=local<self.end
        return local>=self.start or local<self.end

    def next_available(self,instant):
        from datetime import timedelta,timezone
        if instant.utcoffset() is None:raise ValueError("Timezone required")
        if not self.is_quiet(instant):return instant
        # Search actual UTC instants, avoiding nonexistent local clock readings.
        cursor=instant.astimezone(timezone.utc)
        for _ in range(2881):
            cursor+=timedelta(minutes=1)
            if not self.is_quiet(cursor):return cursor
        raise RuntimeError("No available delivery time within search budget")
