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


def worker_fleet(capacities,running):
    if not isinstance(capacities,dict) or not isinstance(running,dict) or capacities.keys()!=running.keys() or len(capacities)>1000 or any(not isinstance(v,WorkerCapacity) for v in capacities.values()): raise ValueError('Invalid fleet')
    return {k:v.available(running[k]) for k,v in capacities.items()}


def fleet_capacity(capacities,running):
    return sum(worker_fleet(capacities,running).values())


def fleet_allocate(capacities,running,pending):
    if type(pending) is not int or pending<0: raise ValueError('Invalid demand')
    slots=worker_fleet(capacities,running);result={}
    for k in sorted(slots,key=lambda k:(-slots[k],k)):
        result[k]=min(pending,slots[k]);pending-=result[k]
    return result


def fleet_report(capacities,running,pending):
    allocated=fleet_allocate(capacities,running,pending)
    return {'available':fleet_capacity(capacities,running),'allocated':allocated,'unallocated':pending-sum(allocated.values())}


def fleet_utilization(capacities,running):
    worker_fleet(capacities,running);usable=sum(v.usable() for v in capacities.values())
    return sum(running.values())/usable if usable else None


def fleet_saturated(capacities,running):
    return tuple(k for k,v in worker_fleet(capacities,running).items() if not v)


def fleet_overcommit(capacities,running):
    worker_fleet(capacities,running)
    return {k:v.overcommitted(running[k]) for k,v in capacities.items()}


def fleet_reserve(capacities,reservations):
    if not isinstance(capacities,dict) or not isinstance(reservations,dict) or not reservations.keys()<=capacities.keys(): raise ValueError('Invalid reservations')
    return {k:v.with_reserved(reservations.get(k,v.reserved)) for k,v in capacities.items()}


def fleet_scale_requirement(capacities,running,pending,*,slots_per_worker):
    if type(slots_per_worker) is not int or slots_per_worker<1: raise ValueError('Invalid worker size')
    remaining=fleet_report(capacities,running,pending)['unallocated']
    return -(-remaining//slots_per_worker)


def fleet_require_capacity(capacities,running,pending):
    row=fleet_report(capacities,running,pending)
    if row['unallocated']: raise RuntimeError('Fleet capacity insufficient')
    return row['allocated']
