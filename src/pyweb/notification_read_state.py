from dataclasses import dataclass, replace
from datetime import datetime, timezone

@dataclass(frozen=True)
class ReadState:
    created_at: datetime
    read_at: datetime | None = None
    def __post_init__(self):
        if self.created_at.utcoffset() is None or (self.read_at is not None and (self.read_at.utcoffset() is None or self.read_at.astimezone(timezone.utc)<self.created_at.astimezone(timezone.utc))):
            raise ValueError("Invalid notification timestamps")
    @property
    def unread(self):
        return self.read_at is None
    def mark_read(self, now):
        if now.utcoffset() is None or now.astimezone(timezone.utc)<self.created_at.astimezone(timezone.utc):
            raise ValueError("Invalid read timestamp")
        return self if not self.unread else replace(self,read_at=now.astimezone(timezone.utc))
    def mark_unread(self):
        return replace(self,read_at=None)

    @property
    def read_latency_seconds(self):
        """Elapsed absolute seconds, independent of local time-zone transitions."""
        if self.unread:
            return None
        return (self.read_at.astimezone(timezone.utc) - self.created_at.astimezone(timezone.utc)).total_seconds()
