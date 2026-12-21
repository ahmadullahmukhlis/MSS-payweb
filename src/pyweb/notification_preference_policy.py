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

    def channels(self):
        return tuple(sorted(self.enabled))

    def topics(self):
        return tuple(sorted(self.muted_topics))

    def channel_enabled(self,channel):
        return channel in self.enabled

    def topic_muted(self,topic):
        return topic in self.muted_topics

    def with_channels(self,changes):
        if not isinstance(changes,dict) or len(changes)>1000: raise ValueError('Invalid channels')
        result=self
        for channel,enabled in changes.items(): result=result.with_channel(channel,enabled)
        return result

    def with_topics(self,changes):
        if not isinstance(changes,dict) or len(changes)>1000: raise ValueError('Invalid topics')
        result=self
        for topic,muted in changes.items(): result=result.with_topic(topic,muted)
        return result

    def decision(self,channel,topic):
        if not isinstance(channel,str) or not channel or not isinstance(topic,str) or not topic: raise ValueError('Invalid preference query')
        return {'allowed':self.allows(channel,topic),'reason':'channel_disabled' if channel not in self.enabled else 'topic_muted' if topic in self.muted_topics else 'allowed'}

    def select_report(self,channels,topic):
        if not isinstance(channels,(tuple,list)) or len(channels)>1000: raise ValueError('Invalid channels')
        return {channel:self.decision(channel,topic) for channel in channels}

    def restrict(self,other):
        if not isinstance(other,NotificationPreferences): raise TypeError('Expected preferences')
        return NotificationPreferences(self.enabled&other.enabled,self.muted_topics|other.muted_topics)

    def as_dict(self):
        return {'enabled':list(self.channels()),'muted_topics':list(self.topics())}

    @classmethod
    def from_dict(cls,document):
        if not isinstance(document,dict) or set(document)!={'enabled','muted_topics'} or any(not isinstance(v,list) for v in document.values()): raise ValueError('Invalid document')
        return cls(document['enabled'],document['muted_topics'])

    def allowed_channels(self,channels,topic):
        return tuple(k for k,v in self.select_report(channels,topic).items() if v['allowed'])

    def denied_channels(self,channels,topic):
        return tuple(k for k,v in self.select_report(channels,topic).items() if not v['allowed'])

    def require_channel(self,channel,topic):
        if not self.decision(channel,topic)['allowed']: raise PermissionError('Notification preference denied')
        return channel

    def require_channels(self,channels,topic):
        report=self.select_report(channels,topic)
        if any(not row['allowed'] for row in report.values()): raise PermissionError('Notification preference denied')
        return tuple(report)

    def channel_count(self):
        return len(self.enabled)

    def muted_count(self):
        return len(self.muted_topics)

    def changes(self,other):
        if not isinstance(other,NotificationPreferences): raise TypeError('Expected preferences')
        return {'enabled':tuple(sorted(other.enabled-self.enabled)),'disabled':tuple(sorted(self.enabled-other.enabled)),'muted':tuple(sorted(other.muted_topics-self.muted_topics)),'unmuted':tuple(sorted(self.muted_topics-other.muted_topics))}

    def restrict_channels(self,channels):
        other=NotificationPreferences(channels)
        return NotificationPreferences(self.enabled&other.enabled,self.muted_topics)

    def delivery_report(self,channels,topic):
        report=self.select_report(channels,topic)
        return {'allowed':tuple(k for k,v in report.items() if v['allowed']),'denied':{k:v['reason'] for k,v in report.items() if not v['allowed']}}
