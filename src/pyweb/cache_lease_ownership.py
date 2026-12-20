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
