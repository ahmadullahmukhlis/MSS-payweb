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
