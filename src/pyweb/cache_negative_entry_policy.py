from dataclasses import dataclass
from datetime import datetime,timedelta,timezone

@dataclass(frozen=True)
class NegativeEntry:
    reason: str
    expires_at: datetime
    def __post_init__(self):
        if self.reason not in ("not_found","empty_result") or self.expires_at.utcoffset() is None:
            raise ValueError("Invalid negative entry")
    @classmethod
    def create(cls,reason,now,ttl):
        if now.utcoffset() is None or not isinstance(ttl,timedelta) or not timedelta(0)<ttl<=timedelta(days=1):
            raise ValueError("Invalid negative cache lifetime")
        return cls(reason,now.astimezone(timezone.utc)+ttl)
    def active(self,now):
        if now.utcoffset() is None: raise ValueError("Timezone required")
        return now<self.expires_at
    def remaining(self,now):
        self.active(now)
        return max(timedelta(0),self.expires_at.astimezone(timezone.utc)-now.astimezone(timezone.utc))
    def as_dict(self):
        return {"reason":self.reason,"expires_at":self.expires_at.astimezone(timezone.utc).isoformat()}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={"reason","expires_at"} or not isinstance(value["expires_at"],str) or len(value["expires_at"])>64:
            raise ValueError("Invalid negative entry document")
        return cls(value["reason"],datetime.fromisoformat(value["expires_at"]).astimezone(timezone.utc)) if datetime.fromisoformat(value["expires_at"]).utcoffset() is not None else cls(value["reason"],datetime.fromisoformat(value["expires_at"]))
