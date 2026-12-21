from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from secrets import token_urlsafe
from threading import Lock

@dataclass(frozen=True)
class Lease:
    token: str
    expires_at: datetime

class LocalLeaseStore:
    def __init__(self):
        self._leases={}
        self._lock=Lock()
    @staticmethod
    def _validate(key,now):
        if not isinstance(key,str) or not key or now.utcoffset() is None:
            raise ValueError("Invalid lease request")
    def acquire(self,key,now,ttl):
        self._validate(key,now)
        if not isinstance(ttl,timedelta) or ttl<=timedelta(0):
            raise ValueError("Invalid lease duration")
        now=now.astimezone(timezone.utc)
        with self._lock:
            current=self._leases.get(key)
            if current and current.expires_at>now: return None
            lease=Lease(token_urlsafe(24),now+ttl)
            self._leases[key]=lease
            return lease
    def release(self,key,token):
        with self._lock:
            current=self._leases.get(key)
            if current is None or current.token!=token: return False
            del self._leases[key]
            return True
    def renew(self,key,token,now,ttl):
        self._validate(key,now)
        if not isinstance(ttl,timedelta) or ttl<=timedelta(0): raise ValueError("Invalid lease duration")
        now=now.astimezone(timezone.utc)
        with self._lock:
            current=self._leases.get(key)
            if current is None or current.token!=token or current.expires_at<=now: return None
            updated=Lease(token,now+ttl)
            self._leases[key]=updated
            return updated

    def active(self,key,now):
        self._validate(key,now)
        with self._lock:
            lease=self._leases.get(key)
            return bool(lease and lease.expires_at>now.astimezone(timezone.utc))

    def owns(self,key,token,now):
        self._validate(key,now)
        with self._lock:
            lease=self._leases.get(key)
            return bool(lease and lease.token==token and lease.expires_at>now.astimezone(timezone.utc))

    def remaining(self,key,now):
        self._validate(key,now)
        with self._lock:
            lease=self._leases.get(key)
            return max(timedelta(0),lease.expires_at-now.astimezone(timezone.utc)) if lease else timedelta(0)

    def prune(self,now):
        self._validate("_",now)
        with self._lock:
            expired=tuple(k for k,v in self._leases.items() if v.expires_at<=now.astimezone(timezone.utc))
            for key in expired: del self._leases[key]
            return expired

    def inventory(self,now):
        self._validate("_",now)
        with self._lock:
            return {k:v.expires_at for k,v in self._leases.items() if v.expires_at>now.astimezone(timezone.utc)}

    def acquire_many(self,keys,now,ttl):
        keys=self._keys(keys,now)
        if not isinstance(ttl,timedelta) or ttl<=timedelta(0): raise ValueError("Invalid lease duration")
        now=now.astimezone(timezone.utc)
        with self._lock:
            if any(k in self._leases and self._leases[k].expires_at>now for k in keys): return None
            rows={k:Lease(token_urlsafe(24),now+ttl) for k in keys}
            self._leases.update(rows);return rows

    def release_many(self,tokens):
        if not isinstance(tokens,dict) or len(tokens)>1000 or any(not isinstance(k,str) or not k or not isinstance(v,str) for k,v in tokens.items()): raise ValueError("Invalid tokens")
        with self._lock:
            if any(k not in self._leases or self._leases[k].token!=v for k,v in tokens.items()): return False
            for key in tokens: del self._leases[key]
            return True

    def renew_many(self,tokens,now,ttl):
        if not isinstance(tokens,dict) or len(tokens)>1000 or any(not isinstance(v,str) for v in tokens.values()): raise ValueError("Invalid tokens")
        keys=self._keys(list(tokens),now)
        if not isinstance(ttl,timedelta) or ttl<=timedelta(0): raise ValueError("Invalid lease duration")
        now=now.astimezone(timezone.utc)
        with self._lock:
            if any(k not in self._leases or self._leases[k].token!=tokens[k] or self._leases[k].expires_at<=now for k in keys): return None
            rows={k:Lease(tokens[k],now+ttl) for k in keys};self._leases.update(rows);return rows

    def active_count(self,now):
        return len(self.inventory(now))

    def lease_report(self,now):
        active=self.inventory(now)
        return {"active":len(active),"next_expiry":min(active.values(),default=None)}

    def _keys(self,keys,now):
        from itertools import islice
        self._validate("_",now)
        if isinstance(keys,(str,bytes)): raise ValueError("Expected keys")
        rows=tuple(islice(keys,1001))
        if not 1<=len(rows)<=1000 or len(set(rows))!=len(rows): raise ValueError("Invalid keys")
        for key in rows: self._validate(key,now)
        return rows
