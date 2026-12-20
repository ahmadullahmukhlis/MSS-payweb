from dataclasses import dataclass

@dataclass(frozen=True)
class NotificationPreferences:
    enabled: frozenset
    muted_topics: frozenset = frozenset()
    def __post_init__(self):
        for attr in ("enabled","muted_topics"):
            values=getattr(self,attr)
            if isinstance(values,str): raise ValueError("Expected collection")
            from itertools import islice
            rows=tuple(islice(values,1001))
            if len(rows)>1000:raise ValueError('Preference budget exceeded')
            values=frozenset(rows)
            if any(not isinstance(v,str) or not v for v in values): raise ValueError("Invalid preference")
            object.__setattr__(self,attr,values)
    def allows(self,channel,topic):
        return channel in self.enabled and topic not in self.muted_topics
    def select(self,channels,topic):
        return tuple(dict.fromkeys(c for c in channels if self.allows(c,topic)))

    def with_channel(self,channel,enabled):
        if not isinstance(channel,str) or not channel or type(enabled) is not bool:raise ValueError("Invalid preference")
        channels=self.enabled|{channel} if enabled else self.enabled-{channel}
        return NotificationPreferences(channels,self.muted_topics)

    def with_topic(self,topic,muted):
        if not isinstance(topic,str) or not topic or type(muted) is not bool:raise ValueError("Invalid preference")
        topics=self.muted_topics|{topic} if muted else self.muted_topics-{topic}
        return NotificationPreferences(self.enabled,topics)
