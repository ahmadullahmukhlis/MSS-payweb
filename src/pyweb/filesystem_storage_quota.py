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
