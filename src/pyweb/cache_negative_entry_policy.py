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
        return now.astimezone(timezone.utc)<self.expires_at.astimezone(timezone.utc)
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

def negative_state(entry,now):
    if not isinstance(entry,NegativeEntry): raise TypeError('Expected negative entry')
    return 'active' if entry.active(now) else 'expired'

def negative_ttl_inventory(entries,now):
    return {k:negative_entry_seconds(v,now) for k,v in negative_inventory(entries).items()}

def negative_active_inventory(entries,now):
    return {k:v for k,v in negative_inventory(entries).items() if v.active(now)}

def negative_select_reason(entries,reason,*,now=None):
    if reason not in ('not_found','empty_result'): raise ValueError('Invalid reason')
    return {k:v for k,v in negative_inventory(entries).items() if v.reason==reason and (now is None or v.active(now))}

def negative_next_expiry(entries,now):
    return min((v.expires_at for v in negative_active_inventory(entries,now).values()),default=None)

def negative_inventory_report(entries,now):
    entries=negative_inventory(entries)
    return {'total':len(entries),'active':negative_active_keys(entries,now),'expired':negative_expired_keys(entries,now),'reasons':negative_reason_report(entries,now)}

def negative_cap_inventory(entries,deadline):
    return {k:negative_entry_cap(v,deadline) for k,v in negative_inventory(entries).items()}

def negative_expiring_keys(entries,now,within):
    if not isinstance(within,timedelta) or within<timedelta(0): raise ValueError('Invalid expiry window')
    return tuple(k for k,v in negative_active_inventory(entries,now).items() if v.remaining(now)<=within)

def negative_inventory_document(entries):
    return {k:v.as_dict() for k,v in negative_inventory(entries).items()}

def negative_inventory_from_document(document):
    if not isinstance(document,dict) or len(document)>1000: raise ValueError('Invalid document')
    return negative_inventory({k:NegativeEntry.from_dict(v) for k,v in document.items()})
