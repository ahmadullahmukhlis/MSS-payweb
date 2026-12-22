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
            if any(k not in self._reservations or type(v) is not int or not 0<=v<=self._reservations[k] for k,v in actual.items()):raise ValueError('Invalid commitment')
            next_quota=self._quota.reserve(sum(actual.values()))
            for k in actual:del self._reservations[k]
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
        with self._guard:return self._reservations[token]

    def reservation_count(self):
        with self._guard:return len(self._reservations)

    def require_available(self,size):
        if type(size) is not int or size<0:raise ValueError('Invalid size')
        with self._guard:
            if size>self.remaining():raise ValueError('Quota exceeded')
            return self.remaining()-size

    def reservation_resize(self,token,size):
        if type(size) is not int or size<1:raise ValueError('Invalid size')
        with self._guard:
            old=self._reservations[token]
            if size-old>self.remaining():raise ValueError('Quota exceeded')
            self._reservations[token]=size
            return size

    def reservation_split(self,token,sizes):
        from itertools import islice
        rows=tuple(islice(sizes,101))
        if not 1<=len(rows)<=100 or any(type(v) is not int or v<1 for v in rows):raise ValueError('Invalid split')
        with self._guard:
            original=self._reservations[token]
            if sum(rows)!=original:raise ValueError('Split must preserve reservation size')
            del self._reservations[token]
            try:return self.reserve_batch(rows)
            except BaseException:
                self._reservations[token]=original
                raise

    def write_batch(self,sizes,writer):
        from .orm_tools import sync_call
        if not callable(writer):raise TypeError('Expected writer')
        with self.batch_scope(sizes) as tokens:
            actual=sync_call(writer,tuple(self.reservation_size(t) for t in tokens))
            if not isinstance(actual,(list,tuple)) or len(actual)!=len(tokens):raise ValueError('Invalid writer results')
            return self.commit_batch(dict(zip(tokens,actual)))
