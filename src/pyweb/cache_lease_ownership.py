from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from secrets import token_urlsafe
from threading import Lock

@dataclass(frozen=True)
class Lease:
    token: str
    expires_at: datetime

class LocalLeaseStore:
    def __init__(self,*,maximum=10000):
        if type(maximum) is not int or not 1<=maximum<=100000:
            raise ValueError("Invalid lease capacity")
        self._maximum=maximum
        self._leases={}
        self._lock=Lock()
    @staticmethod
    def _validate(key,now):
        if not isinstance(key,str) or not 1<=len(key)<=1024 or not isinstance(now,datetime) or now.utcoffset() is None:
            raise ValueError("Invalid lease request")
    def _reclaim_expired(self,now):
        expired=tuple(k for k,v in self._leases.items() if v.expires_at<=now)
        for key in expired:
            del self._leases[key]
        return expired

    def capacity_report(self,now):
        self._validate("_",now)
        with self._lock:
            self._reclaim_expired(now.astimezone(timezone.utc))
            return {"active":len(self._leases),"maximum":self._maximum,
                    "remaining":self._maximum-len(self._leases)}

    def acquire(self,key,now,ttl):
        self._validate(key,now)
        if not isinstance(ttl,timedelta) or ttl<=timedelta(0):
            raise ValueError("Invalid lease duration")
        now=now.astimezone(timezone.utc)
        with self._lock:
            current=self._leases.get(key)
            if current and current.expires_at>now: return None
            if len(self._leases)>=self._maximum:
                self._reclaim_expired(now)
            if len(self._leases)>=self._maximum:
                return None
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
            return self._reclaim_expired(now.astimezone(timezone.utc))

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
            if len(self._leases)+sum(k not in self._leases for k in keys)>self._maximum:
                self._reclaim_expired(now)
            if len(self._leases)+sum(k not in self._leases for k in keys)>self._maximum:
                return None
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
        if not 1<=len(rows)<=1000: raise ValueError("Invalid keys")
        for key in rows: self._validate(key,now)
        if len(set(rows))!=len(rows): raise ValueError("Invalid keys")
        return rows

def lease_token_inventory(leases):
    if not isinstance(leases,dict) or not 1<=len(leases)<=1000 or any(not isinstance(k,str) or not k or not isinstance(v,Lease) or not isinstance(v.token,str) or not v.token or not isinstance(v.expires_at,datetime) or v.expires_at.utcoffset() is None for k,v in leases.items()): raise ValueError('Invalid lease inventory')
    return {k:v.token for k,v in leases.items()}

def lease_expiry_inventory(leases):
    lease_token_inventory(leases)
    return {k:v.expires_at.astimezone(timezone.utc) for k,v in leases.items()}

def lease_owns_many(store,tokens,now):
    if not isinstance(tokens,dict) or not 1<=len(tokens)<=1000 or any(not isinstance(v,str) or not v for v in tokens.values()): raise ValueError('Invalid tokens')
    keys=store._keys(list(tokens),now);now=now.astimezone(timezone.utc)
    with store._lock: return all(k in store._leases and store._leases[k].token==tokens[k] and store._leases[k].expires_at>now for k in keys)

def lease_require_ownership(store,tokens,now):
    if not lease_owns_many(store,tokens,now): raise RuntimeError('Lease ownership lost')
    return True

def lease_acquire_required(store,keys,now,ttl):
    rows=store.acquire_many(keys,now,ttl)
    if rows is None: raise RuntimeError('Lease unavailable')
    return rows

def lease_renew_required(store,tokens,now,ttl):
    rows=store.renew_many(tokens,now,ttl)
    if rows is None: raise RuntimeError('Lease ownership lost')
    return rows

def lease_release_required(store,tokens):
    if not store.release_many(tokens): raise RuntimeError('Lease release denied')
    return True

def lease_scope(store,keys,now,ttl):
    from contextlib import contextmanager
    @contextmanager
    def scope():
        rows=lease_acquire_required(store,keys,now,ttl)
        try: yield rows
        finally: store.release_many(lease_token_inventory(rows))
    return scope()

def lease_guarded_operation(store,keys,now,ttl,operation):
    from .orm_tools import sync_call
    if not callable(operation): raise TypeError('Expected operation')
    with lease_scope(store,keys,now,ttl) as rows: return sync_call(operation,rows)

def lease_remaining_report(store,keys,now):
    rows=store._keys(keys,now);now=now.astimezone(timezone.utc)
    with store._lock:
        return {k:max(timedelta(0),store._leases[k].expires_at-now) if k in store._leases else timedelta(0) for k in rows}


def lease_extend_many(store,tokens,now,ttl):
    """Extend live leases to at least now + TTL, preserving longer deadlines."""
    if not isinstance(tokens,dict) or not 1<=len(tokens)<=1000 or any(not isinstance(v,str) or not v for v in tokens.values()):
        raise ValueError("Invalid tokens")
    keys=store._keys(list(tokens),now)
    if not isinstance(ttl,timedelta) or ttl<=timedelta(0):
        raise ValueError("Invalid lease duration")
    now=now.astimezone(timezone.utc)
    deadline=now+ttl
    tokens=dict(tokens)
    with store._lock:
        if any(k not in store._leases or store._leases[k].token!=tokens[k] or store._leases[k].expires_at<=now for k in keys):
            return None
        rows={k:Lease(tokens[k],max(deadline,store._leases[k].expires_at)) for k in keys}
        store._leases.update(rows)
        return rows
