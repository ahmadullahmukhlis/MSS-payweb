from dataclasses import dataclass

@dataclass(frozen=True)
class WorkerCapacity:
    slots: int
    reserved: int = 0
    def __post_init__(self):
        if type(self.slots) is not int or type(self.reserved) is not int or not 0<=self.reserved<=self.slots or self.slots<1:
            raise ValueError("Invalid worker capacity")
    def available(self, running):
        if type(running) is not int or running<0: raise ValueError("Invalid running count")
        return max(0,self.slots-self.reserved-running)
    def can_accept(self,running):
        return self.available(running)>0
    def allocation(self,running,pending):
        if type(pending) is not int or pending<0: raise ValueError("Invalid pending count")
        return min(pending,self.available(running))

    def utilization(self,running):
        self.available(running)
        usable=self.slots-self.reserved
        return running/usable if usable else None

    def saturated(self,running):
        return not self.can_accept(running)

    def usable(self):
        return self.slots-self.reserved

    def overcommitted(self,running):
        self.available(running)
        return max(0,running-self.usable())

    def with_reserved(self,reserved):
        return WorkerCapacity(self.slots,reserved)

    def with_slots(self,slots):
        return WorkerCapacity(slots,self.reserved)

    def additional_slots(self,running,pending):
        self.available(running)
        if type(pending) is not int or pending<0: raise ValueError('Invalid demand')
        return max(0,self.reserved+running+pending-self.slots)

    def unallocated(self,running,pending):
        return pending-self.allocation(running,pending)

    def plan(self,running,pending):
        allocated=self.allocation(running,pending)
        return {'available':self.available(running),'allocated':allocated,'unallocated':pending-allocated,'overcommitted':self.overcommitted(running)}

    def require_slots(self,running,needed):
        if type(needed) is not int or needed<0: raise ValueError('Invalid demand')
        if self.available(running)<needed: raise RuntimeError('Insufficient worker capacity')
        return needed

    def as_dict(self):
        return {'slots':self.slots,'reserved':self.reserved}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={'slots','reserved'}: raise ValueError('Invalid capacity document')
        return cls(**value)
