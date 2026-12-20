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
