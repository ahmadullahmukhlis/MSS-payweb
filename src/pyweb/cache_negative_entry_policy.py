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


def negative_entry_json(entry):
    import json
    if not isinstance(entry,NegativeEntry): raise TypeError('Expected negative entry')
    return json.dumps(entry.as_dict(),sort_keys=True,separators=(',',':'))


def negative_entry_parse(raw):
    import json
    if not isinstance(raw,str) or len(raw)>1024: raise ValueError('Invalid negative entry')
    def pairs(items):
        result={}
        for k,v in items:
            if k in result: raise ValueError('Duplicate field')
            result[k]=v
        return result
    return NegativeEntry.from_dict(json.loads(raw,object_pairs_hook=pairs))


def negative_entry_seconds(entry,now):
    from math import ceil
    return ceil(entry.remaining(now).total_seconds())


def negative_entry_renew(entry,now,ttl):
    if not entry.active(now): raise ValueError('Expired entry cannot be renewed')
    return NegativeEntry.create(entry.reason,now,ttl)


def negative_entry_cap(entry,deadline):
    if deadline.utcoffset() is None: raise ValueError('Aware deadline required')
    return NegativeEntry(entry.reason,min(entry.expires_at.astimezone(timezone.utc),deadline.astimezone(timezone.utc)))


def negative_inventory(entries):
    if not isinstance(entries,dict) or len(entries)>1000 or any(not isinstance(k,str) or not k or not isinstance(v,NegativeEntry) for k,v in entries.items()): raise ValueError('Invalid negative inventory')
    return dict(entries)


def negative_active_keys(entries,now):
    return tuple(k for k,v in negative_inventory(entries).items() if v.active(now))


def negative_expired_keys(entries,now):
    return tuple(k for k,v in negative_inventory(entries).items() if not v.active(now))


def negative_reason_report(entries,now):
    from collections import Counter
    return dict(Counter(v.reason for v in negative_inventory(entries).values() if v.active(now)))


def negative_lookup(cache,key,now,loader,*,ttl,reason='not_found'):
    from .orm_tools import sync_call
    if not callable(loader): raise TypeError('Expected loader')
    marker=object();value=cache.get(key,marker)
    if isinstance(value,NegativeEntry) and value.active(now): return None
    if value is not marker and not isinstance(value,NegativeEntry): return value
    value=sync_call(loader)
    if value is None:
        entry=NegativeEntry.create(reason,now,ttl);cache.put(key,entry,negative_entry_seconds(entry,now))
    return value
