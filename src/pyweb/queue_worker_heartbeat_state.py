from dataclasses import dataclass
from datetime import datetime,timedelta,timezone
@dataclass(frozen=True)
class WorkerHeartbeat:
    worker_id: str
    last_seen: datetime
    ttl: timedelta
    def __post_init__(self):
        if not isinstance(self.worker_id,str) or not self.worker_id or self.last_seen.utcoffset() is None or self.ttl<=timedelta(0):
            raise ValueError("Invalid heartbeat")
    def age(self,now):
        if now.utcoffset() is None: raise ValueError("Timezone required")
        return max(timedelta(0),now.astimezone(timezone.utc)-self.last_seen.astimezone(timezone.utc))
    def is_alive(self,now):
        return self.age(now)<self.ttl
    def expires_at(self):
        return self.last_seen.astimezone(timezone.utc)+self.ttl


    def renew(self,now):
        if not isinstance(now,datetime) or now.utcoffset() is None or now.astimezone(timezone.utc)<self.last_seen.astimezone(timezone.utc):raise ValueError("Invalid renewal instant")
        return WorkerHeartbeat(self.worker_id,now,self.ttl)
