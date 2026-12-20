from dataclasses import dataclass
from datetime import datetime,timedelta,timezone

@dataclass(frozen=True)
class RetentionPolicy:
    lifetime: timedelta
    def __post_init__(self):
        if not isinstance(self.lifetime,timedelta) or self.lifetime<=timedelta(0): raise ValueError("Invalid retention")
    def deadline(self,created):
        if created.utcoffset() is None: raise ValueError("Timezone required")
        return created.astimezone(timezone.utc)+self.lifetime
    def eligible(self,created,now,*,protected=False):
        if now.utcoffset() is None: raise ValueError("Timezone required")
        return not protected and now>=self.deadline(created)
    def plan(self,records,now):
        return tuple(key for key,created,protected in records if self.eligible(created,now,protected=protected))
