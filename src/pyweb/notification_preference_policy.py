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

def preference_digest(preferences):
    import hashlib,json
    if not isinstance(preferences,NotificationPreferences):raise TypeError("Expected preferences")
    return hashlib.sha256(json.dumps(preferences.as_dict(),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def preference_patch(preferences,*,channels=None,topics=None):
    if not isinstance(preferences,NotificationPreferences):raise TypeError("Expected preferences")
    return preferences.with_channels({} if channels is None else channels).with_topics({} if topics is None else topics)

def preference_patch_preview(preferences,**patch):
    updated=preference_patch(preferences,**patch)
    return {"before":preference_digest(preferences),"after":preference_digest(updated),"changes":preferences.changes(updated)}

def preference_confirm_patch(preferences,expected,**patch):
    import hmac
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(preference_digest(preferences),expected):raise RuntimeError("Preferences changed")
    return preference_patch(preferences,**patch)

def preference_restricted_patch(preferences,policy,**patch):
    updated=preference_patch(preferences,**patch)
    if not updated.enabled<=policy.enabled or not policy.muted_topics<=updated.muted_topics:raise PermissionError("Preference exceeds policy")
    return updated

def preference_patch_authorized(preferences,*,actor,authorize,**patch):
    from .orm_tools import sync_call
    updated=preference_patch(preferences,**patch)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,preferences.changes(updated)) is not True:raise PermissionError("Preference update denied")
    return updated

def preference_cas_update(load,save,identity,expected,**patch):
    from .orm_tools import sync_call
    previous=sync_call(load,identity)
    updated=preference_confirm_patch(previous,expected,**patch)
    if sync_call(save,identity,expected,updated.as_dict()) is not True:raise RuntimeError("Preference update conflict")
    return updated

def preference_patch_batch(rows,patches):
    if not isinstance(rows,dict) or not isinstance(patches,dict) or len(rows)>1000 or not patches.keys()<=rows.keys():raise ValueError("Invalid batch")
    return {k:preference_patch(v,**patches[k]) if k in patches else v for k,v in rows.items()}

def preference_patch_changes(previous,current):
    if previous.keys()!=current.keys():raise ValueError("Recipient inventory changed")
    return {k:previous[k].changes(v) for k,v in current.items() if v!=previous[k]}

def preference_delivery_matrix(preferences,channels,topic):
    if not isinstance(preferences,dict) or len(preferences)>1000:raise ValueError("Invalid preference inventory")
    return {k:v.delivery_report(channels,topic) for k,v in preferences.items()}

def preference_topic_decisions(preferences,channel,topics):
    if not isinstance(topics,(list,tuple)) or len(topics)>1000 or any(not isinstance(t,str) or not t for t in topics): raise ValueError('Invalid topics')
    return {t:preferences.decision(channel,t) for t in topics}

def preference_allowed_topics(preferences,channel,topics):
    return tuple(k for k,v in preference_topic_decisions(preferences,channel,topics).items() if v['allowed'])

def preference_denied_topics(preferences,channel,topics):
    return tuple(k for k,v in preference_topic_decisions(preferences,channel,topics).items() if not v['allowed'])

def preference_common_policy(policies):
    if not isinstance(policies,(list,tuple)) or not 1<=len(policies)<=100 or any(not isinstance(v,NotificationPreferences) for v in policies): raise ValueError('Invalid preferences')
    result=policies[0]
    for item in policies[1:]: result=result.restrict(item)
    return result

def preference_opt_out_all(preferences):
    return NotificationPreferences([],preferences.muted_topics)

def preference_mute_topics(preferences,topics):
    if not isinstance(topics,(list,tuple)) or len(topics)>1000: raise ValueError('Invalid topics')
    return preferences.with_topics(dict.fromkeys(topics,True))

def preference_dispatch_allowed(preferences,channels,topic,send):
    from .orm_tools import sync_call
    if not callable(send): raise TypeError('Expected sender')
    return {c:sync_call(send,c) for c in preferences.allowed_channels(channels,topic)}

def preference_require_topic(preferences,channel,topics):
    report=preference_topic_decisions(preferences,channel,topics)
    if not all(v['allowed'] for v in report.values()): raise PermissionError('Topic denied')
    return tuple(report)

def preference_channel_coverage(preferences,available):
    if not isinstance(available,(tuple,list)) or len(available)>1000 or any(not isinstance(c,str) or not c for c in available): raise ValueError('Invalid channels')
    known=set(available)
    return {'enabled':tuple(sorted(preferences.enabled&known)),'unavailable':tuple(sorted(preferences.enabled-known)),'disabled':tuple(sorted(known-preferences.enabled))}

def preference_dispatch_plan(preferences,topics,channels):
    if not isinstance(topics,(list,tuple)) or len(topics)>100 or not isinstance(channels,(list,tuple)) or len(channels)>100: raise ValueError('Invalid plan')
    return tuple((topic,channel) for topic in dict.fromkeys(topics) for channel in preferences.allowed_channels(channels,topic))
