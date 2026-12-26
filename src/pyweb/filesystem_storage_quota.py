from dataclasses import dataclass

@dataclass(frozen=True)
class StorageQuota:
    limit:int
    used:int=0
    def __post_init__(self):
        if type(self.limit) is not int or type(self.used) is not int or self.limit<0 or self.used<0:
            raise ValueError("Invalid quota")
    @property
    def remaining(self): return max(0,self.limit-self.used)
    @property
    def exceeded(self): return self.used>self.limit
    def allows(self,size):
        if type(size) is not int or size<0: raise ValueError("Invalid size")
        return not self.exceeded and size<=self.remaining
    def reserve(self,size):
        if not self.allows(size): raise ValueError("Quota exceeded")
        return StorageQuota(self.limit,self.used+size)
    def release(self,size):
        if type(size) is not int or not 0<=size<=self.used: raise ValueError("Invalid release")
        return StorageQuota(self.limit,self.used-size)

    def replace(self,old_size,new_size):
        if type(old_size) is not int or not 0<=old_size<=self.used or type(new_size) is not int or new_size<0:
            raise ValueError("Invalid object sizes")
        usage=self.used-old_size+new_size
        if usage>self.limit:raise ValueError("Quota exceeded")
        return StorageQuota(self.limit,usage)

    def utilization(self):
        return self.used / self.limit if self.limit else None

    def resize(self,limit):
        return StorageQuota(limit,self.used)

    def reserve_many(self,sizes):
        return self.reserve(_quota_total(sizes))

    def release_many(self,sizes):
        return self.release(_quota_total(sizes))

    def replacement_batch(self,changes):
        from itertools import islice
        rows=tuple(islice(changes,1001))
        if len(rows)>1000 or any(not isinstance(row,(list,tuple)) or len(row)!=2 for row in rows):
            raise ValueError("Invalid replacements")
        old=_quota_total(row[0] for row in rows)
        new=_quota_total(row[1] for row in rows)
        return self.replace(old,new)

    def can_reserve_many(self,sizes):
        return self.allows(_quota_total(sizes))

    def as_dict(self):
        return {"limit":self.limit,"used":self.used}

    @classmethod
    def from_dict(cls,document):
        if not isinstance(document,dict) or set(document)!={"limit","used"}:
            raise ValueError("Invalid quota document")
        return cls(**document)

    def report(self):
        return {**self.as_dict(),"remaining":self.remaining,"exceeded":self.exceeded,"utilization":self.utilization()}

    def admission_plan(self,sizes):
        from itertools import islice
        rows=tuple(islice(sizes,1001))
        _quota_total(rows)
        remaining=self.remaining
        accepted=[]
        rejected=[]
        for index,size in enumerate(rows):
            if not self.exceeded and size<=remaining:
                remaining-=size
                accepted.append(index)
            else:
                rejected.append(index)
        return {"accepted":tuple(accepted),"rejected":tuple(rejected),"remaining":remaining}


def _quota_total(sizes):
    from itertools import islice
    if isinstance(sizes,(str,bytes)):
        raise ValueError("Expected object sizes")
    rows=tuple(islice(sizes,1001))
    if len(rows)>1000 or any(type(v) is not int or v<0 for v in rows):
        raise ValueError("Invalid object sizes")
    return sum(rows)

class QuotaReservations:
    """Process-local quota accounting; shared deployments require a durable backend."""
    def __init__(self,quota):
        from threading import RLock
        if not isinstance(quota,StorageQuota):raise TypeError("Expected quota")
        self._quota=quota;self._reservations={};self._guard=RLock()

    def pending(self):
        with self._guard:return sum(self._reservations.values())

    def remaining(self):
        with self._guard:return max(0,self._quota.remaining-self.pending())

    def reserve(self,size):
        import secrets
        if type(size) is not int or size<1:raise ValueError("Invalid size")
        with self._guard:
            if size>self.remaining():raise ValueError("Quota exceeded")
            token=secrets.token_hex(16)
            while token in self._reservations:token=secrets.token_hex(16)
            self._reservations[token]=size;return token

    def commit(self,token,actual_size):
        with self._guard:
            maximum=self._reservations[token]
            if type(actual_size) is not int or not 0<=actual_size<=maximum:raise ValueError("Reservation exceeded")
            self._quota=self._quota.reserve(actual_size)
            del self._reservations[token];return self._quota

    def cancel(self,token):
        with self._guard:return self._reservations.pop(token,None) is not None

    def release(self,size):
        with self._guard:
            self._quota=self._quota.release(size);return self._quota

    def resize(self,limit):
        with self._guard:
            candidate=self._quota.resize(limit)
            if candidate.exceeded or self.pending()>candidate.remaining:raise ValueError("Outstanding reservations exceed quota")
            self._quota=candidate;return candidate

    def scope(self,size):
        from contextlib import contextmanager
        @contextmanager
        def reservation():
            token=self.reserve(size)
            try:yield token
            finally:self.cancel(token)
        return reservation()

    def write(self,size,writer):
        from .orm_tools import sync_call
        with self.scope(size) as token:
            actual=sync_call(writer,size)
            return self.commit(token,actual)

    def report(self):
        with self._guard:return {**self._quota.report(),"pending":self.pending(),"available":self.remaining(),"reservations":len(self._reservations)}

    def reserve_batch(self,sizes):
        from itertools import islice
        rows=tuple(islice(sizes,101))
        if not 1<=len(rows)<=100 or any(type(v) is not int or v<1 for v in rows):raise ValueError('Invalid reservations')
        with self._guard:
            if sum(rows)>self.remaining():raise ValueError('Quota exceeded')
            tokens=[]
            try:
                for size in rows:tokens.append(self.reserve(size))
            except BaseException:
                for token in tokens:self.cancel(token)
                raise
            return tuple(tokens)

    def commit_batch(self,actual):
        if not isinstance(actual,dict) or not 1<=len(actual)<=100:raise ValueError('Invalid commitments')
        with self._guard:
            if hasattr(self, 'prune_expired'):self.prune_expired()
            if any(k not in self._reservations or type(v) is not int or not 0<=v<=self._reservations[k] for k,v in actual.items()):raise ValueError('Invalid commitment')
            next_quota=self._quota.reserve(sum(actual.values()))
            for k in actual:
                del self._reservations[k]
                if hasattr(self, '_deadlines'):self._deadlines.pop(k,None)
            self._quota=next_quota
            return next_quota

    def cancel_batch(self,tokens):
        if not isinstance(tokens,(list,tuple)) or len(tokens)>100 or any(not isinstance(v,str) for v in tokens):raise ValueError('Invalid tokens')
        with self._guard:return sum(self.cancel(v) for v in dict.fromkeys(tokens))

    def batch_scope(self,sizes):
        from contextlib import contextmanager
        @contextmanager
        def scope():
            tokens=self.reserve_batch(sizes)
            try:yield tokens
            finally:self.cancel_batch(tokens)
        return scope()

    def reservation_size(self,token):
        with self._guard:
            if hasattr(self,"prune_expired"):self.prune_expired()
            return self._reservations[token]

    def reservation_count(self):
        with self._guard:
            if hasattr(self,"prune_expired"):self.prune_expired()
            return len(self._reservations)

    def require_available(self,size):
        if type(size) is not int or size<0:raise ValueError('Invalid size')
        with self._guard:
            if size>self.remaining():raise ValueError('Quota exceeded')
            return self.remaining()-size

    def reservation_resize(self,token,size):
        if type(size) is not int or size<1:raise ValueError('Invalid size')
        with self._guard:
            if hasattr(self, 'prune_expired'):self.prune_expired()
            old=self._reservations[token]
            if size-old>self.remaining():raise ValueError('Quota exceeded')
            self._reservations[token]=size
            return size

    def reservation_split(self,token,sizes):
        from itertools import islice
        rows=tuple(islice(sizes,101))
        if not 1<=len(rows)<=100 or any(type(v) is not int or v<1 for v in rows):raise ValueError('Invalid split')
        with self._guard:
            if hasattr(self, 'prune_expired'):self.prune_expired()
            original=self._reservations[token]
            if sum(rows)!=original:raise ValueError('Split must preserve reservation size')
            deadlines=getattr(self,'_deadlines',None)
            deadline=deadlines.pop(token) if deadlines is not None else None
            del self._reservations[token]
            try:
                tokens=self.reserve_batch(rows)
                if deadlines is not None:
                    for key in tokens:deadlines[key]=deadline
                return tokens
            except BaseException:
                self._reservations[token]=original
                if deadlines is not None:deadlines[token]=deadline
                raise

    def write_batch(self,sizes,writer):
        from .orm_tools import sync_call
        if not callable(writer):raise TypeError('Expected writer')
        with self.batch_scope(sizes) as tokens:
            actual=sync_call(writer,tuple(self.reservation_size(t) for t in tokens))
            if not isinstance(actual,(list,tuple)) or len(actual)!=len(tokens):raise ValueError('Invalid writer results')
            return self.commit_batch(dict(zip(tokens,actual)))

def quota_batch_sizes(sizes,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid batch size")
    rows=tuple(islice(sizes,maximum+1))
    if len(rows)>maximum or any(type(v) is not int or v<1 for v in rows):raise ValueError("Invalid sizes")
    return rows

def quota_reserve_batch(manager,sizes,*,maximum=100):
    rows=quota_batch_sizes(sizes,maximum=maximum)
    with manager._guard:
        if sum(rows)>manager.remaining():raise ValueError("Quota exceeded")
        tokens=[]
        try:
            for size in rows:tokens.append(manager.reserve(size))
        except BaseException:
            for token in tokens:manager.cancel(token)
            raise
        return tuple(tokens)

def quota_cancel_batch(manager,tokens):
    tokens=tuple(tokens)
    if len(tokens)>1000 or len(set(tokens))!=len(tokens):raise ValueError("Invalid reservation selection")
    with manager._guard:return tuple(token for token in tokens if manager.cancel(token))

def quota_commit_batch(manager,actual):
    if not isinstance(actual,dict) or len(actual)>1000:raise ValueError("Invalid actual sizes")
    with manager._guard:
        if any(k not in manager._reservations or type(v) is not int or not 0<=v<=manager._reservations[k] for k,v in actual.items()):raise ValueError("Invalid reservation")
        candidate=manager._quota.reserve(sum(actual.values()))
        manager._quota=candidate
        for k in actual:del manager._reservations[k]
        return candidate

def quota_batch_scope(manager,sizes,*,maximum=100):
    from contextlib import contextmanager
    @contextmanager
    def scope():
        tokens=quota_reserve_batch(manager,sizes,maximum=maximum)
        try:yield tokens
        finally:quota_cancel_batch(manager,tokens)
    return scope()

def quota_batch_write(manager,sizes,writer,*,maximum=100):
    from .orm_tools import sync_call
    if not callable(writer):raise TypeError("Expected writer")
    rows=quota_batch_sizes(sizes,maximum=maximum)
    with quota_batch_scope(manager,rows,maximum=maximum) as tokens:
        actual=sync_call(writer,rows)
        if not isinstance(actual,(list,tuple)) or len(actual)!=len(tokens):raise ValueError("Size inventory mismatch")
        return quota_commit_batch(manager,dict(zip(tokens,actual)))

def quota_reservation_size(manager,token):
    return manager.reservation_size(token)

def quota_reduce_reservation(manager,token,size):
    with manager._guard:
        if hasattr(manager,"prune_expired"):manager.prune_expired()
        if type(size) is not int or not 1<=size<=manager._reservations[token]:raise ValueError("Invalid reduced size")
        manager._reservations[token]=size
        return size

def quota_reservation_report(manager,tokens):
    from itertools import islice
    if isinstance(tokens,(str,bytes)):raise ValueError("Invalid token selection")
    tokens=tuple(islice(tokens,1001))
    if len(tokens)>1000 or any(not isinstance(k,str) for k in tokens) or len(set(tokens))!=len(tokens):raise ValueError("Invalid token selection")
    with manager._guard:
        if hasattr(manager,"prune_expired"):manager.prune_expired()
        return {k:manager._reservations[k] for k in tokens}

def quota_authorized_reserve(manager,sizes,*,actor,authorize,maximum=100):
    from .orm_tools import sync_call
    rows=quota_batch_sizes(sizes,maximum=maximum)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,rows) is not True:raise PermissionError("Reservation denied")
    return quota_reserve_batch(manager,rows,maximum=maximum)

class TimedQuotaReservations(QuotaReservations):
    def __init__(self,quota,*,clock=None):
        from time import monotonic
        super().__init__(quota)
        self._clock=clock or monotonic
        self._deadlines={}

    def prune_expired(self):
        with self._guard:
            now=self._clock()
            keys=tuple(k for k,v in self._deadlines.items() if v<=now)
            for key in keys:self.cancel(key)
            return keys

    def reserve(self,size,*,ttl=60):
        from math import isfinite
        if type(ttl) not in (int,float) or not isfinite(ttl) or not 0<ttl<=86400:raise ValueError("Invalid lease TTL")
        with self._guard:
            self.prune_expired()
            token=super().reserve(size);self._deadlines[token]=self._clock()+ttl
            return token

    def cancel(self,token):
        with self._guard:
            self._deadlines.pop(token,None)
            return super().cancel(token)

    def commit(self,token,actual_size):
        with self._guard:
            self.prune_expired()
            if token not in self._deadlines:raise RuntimeError("Reservation expired or unknown")
            quota=super().commit(token,actual_size);del self._deadlines[token]
            return quota

    def renew(self,token,ttl):
        from math import isfinite
        if type(ttl) not in (int,float) or not isfinite(ttl) or not 0<ttl<=86400:raise ValueError("Invalid lease TTL")
        with self._guard:
            self.prune_expired()
            if token not in self._deadlines:raise RuntimeError("Reservation expired or unknown")
            self._deadlines[token]=self._clock()+ttl
            return self._deadlines[token]

    def expires_in(self,token):
        with self._guard:
            self.prune_expired()
            return max(0,self._deadlines[token]-self._clock()) if token in self._deadlines else None

    def pending(self):
        with self._guard:
            self.prune_expired()
            return super().pending()

    def lease_inventory(self):
        with self._guard:
            self.prune_expired()
            now=self._clock()
            return tuple({"bytes":self._reservations[k],"expires_in":max(0,v-now)} for k,v in self._deadlines.items())

    def next_expiry(self):
        with self._guard:
            self.prune_expired()
            return min(self._deadlines.values(),default=None)

    def resize(self,limit):
        with self._guard:
            self.prune_expired()
            return super().resize(limit)

    def reserve_timed_batch(self,sizes,*,ttl=60):
        rows=quota_batch_sizes(sizes)
        if not rows:raise ValueError('Empty batch')
        with self._guard:
            self.prune_expired()
            if sum(rows)>self.remaining():raise ValueError('Quota exceeded')
            tokens=[]
            try:
                for size in rows:tokens.append(self.reserve(size,ttl=ttl))
            except BaseException:
                self.cancel_batch(tokens);raise
            return tuple(tokens)

    def renew_batch(self,tokens,ttl):
        from math import isfinite
        if type(ttl) not in (int,float) or not isfinite(ttl) or not 0<ttl<=86400:raise ValueError('Invalid TTL')
        if not isinstance(tokens,(tuple,list)) or not 1<=len(tokens)<=100 or len(set(tokens))!=len(tokens):raise ValueError('Invalid selection')
        with self._guard:
            self.prune_expired()
            if any(t not in self._deadlines for t in tokens):raise KeyError('Expired or unknown lease')
            deadline=self._clock()+ttl
            self._deadlines.update(dict.fromkeys(tokens,deadline))
            return deadline

    def active_tokens(self):
        with self._guard:
            self.prune_expired()
            return tuple(self._deadlines)

    def lease_details(self,token):
        with self._guard:
            self.prune_expired()
            return {'size':self._reservations[token],'deadline':self._deadlines[token],'remaining':max(0,self._deadlines[token]-self._clock())}

    def expiring_tokens(self,within):
        from math import isfinite
        if type(within) not in (int,float) or not isfinite(within) or within<0:raise ValueError('Invalid interval')
        with self._guard:
            self.prune_expired()
            cutoff=self._clock()+within
            return tuple(k for k,v in self._deadlines.items() if v<=cutoff)

    def cancel_expiring(self,within):
        with self._guard:
            keys=self.expiring_tokens(within)
            self.cancel_batch(keys)
            return keys

    def lease_scope(self,size,*,ttl=60):
        from contextlib import contextmanager
        @contextmanager
        def scope():
            token=self.reserve(size,ttl=ttl)
            try:yield token
            finally:self.cancel(token)
        return scope()

    def timed_batch_scope(self,sizes,*,ttl=60):
        from contextlib import contextmanager
        @contextmanager
        def scope():
            tokens=self.reserve_timed_batch(sizes,ttl=ttl)
            try:yield tokens
            finally:self.cancel_batch(tokens)
        return scope()

    def write_timed(self,size,writer,*,ttl=60):
        from .orm_tools import sync_call
        with self.lease_scope(size,ttl=ttl) as token:
            return self.commit(token,sync_call(writer,size))

    def lease_status(self):
        with self._guard:
            self.prune_expired()
            return {**self.report(),'next_expiry':self.next_expiry(),'active_leases':len(self._deadlines)}
