from dataclasses import dataclass

@dataclass(frozen=True)
class NotificationPreferences:
    enabled: frozenset
    muted_topics: frozenset = frozenset()
    def __post_init__(self):
        for attr in ("enabled","muted_topics"):
            values=getattr(self,attr)
            if isinstance(values,str): raise ValueError("Expected collection")
            values=frozenset(values)
            if any(not isinstance(v,str) or not v for v in values): raise ValueError("Invalid preference")
            object.__setattr__(self,attr,values)
    def allows(self,channel,topic):
        return channel in self.enabled and topic not in self.muted_topics
    def select(self,channels,topic):
        return tuple(dict.fromkeys(c for c in channels if self.allows(c,topic)))
