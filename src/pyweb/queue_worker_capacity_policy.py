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

def fleet_total_slots(capacities,running):
    worker_fleet(capacities,running)
    return sum(v.slots for v in capacities.values())

def fleet_reserved_slots(capacities,running):
    worker_fleet(capacities,running)
    return sum(v.reserved for v in capacities.values())

def fleet_usable_slots(capacities,running):
    worker_fleet(capacities,running)
    return sum(v.usable() for v in capacities.values())

def fleet_running_slots(capacities,running):
    worker_fleet(capacities,running)
    return sum(running.values())

def fleet_available_workers(capacities,running):
    return tuple(k for k,n in worker_fleet(capacities,running).items() if n>0)

def fleet_worker_reports(capacities,running):
    worker_fleet(capacities,running)
    return {k:{**v.as_dict(),'running':running[k],'available':v.available(running[k]),'utilization':v.utilization(running[k])} for k,v in capacities.items()}

def fleet_round_robin(capacities,running,pending):
    if type(pending) is not int or pending<0: raise ValueError('Invalid demand')
    slots=worker_fleet(capacities,running);result=dict.fromkeys(slots,0)
    # Allocate whole rounds rather than iterating over individual jobs.
    active=[k for k,n in slots.items() if n]
    while pending and active:
        step=min(min(slots[k]-result[k] for k in active),pending//len(active))
        if not step:
            for k in active[:pending]: result[k]+=1
            break
        for k in active: result[k]+=step
        pending-=step*len(active);active=[k for k in active if result[k]<slots[k]]
    return result

def fleet_apply_allocation(capacities,running,allocation):
    slots=worker_fleet(capacities,running)
    if not isinstance(allocation,dict) or not allocation.keys()<=slots.keys() or any(type(n) is not int or not 0<=n<=slots[k] for k,n in allocation.items()): raise ValueError('Invalid allocation')
    return {k:n+allocation.get(k,0) for k,n in running.items()}

def fleet_release(capacities,running,completed):
    worker_fleet(capacities,running)
    if not isinstance(completed,dict) or not completed.keys()<=running.keys() or any(type(n) is not int or not 0<=n<=running[k] for k,n in completed.items()): raise ValueError('Invalid completion')
    return {k:n-completed.get(k,0) for k,n in running.items()}

def fleet_round_robin_plan(capacities,running,pending):
    allocated=fleet_round_robin(capacities,running,pending)
    return {'allocated':allocated,'running':fleet_apply_allocation(capacities,running,allocated),'unallocated':pending-sum(allocated.values())}

class CapacityReservations:
    """Process-local admission control; distributed deployments need a shared store."""
    def __init__(self,capacity):
        from threading import RLock
        if not isinstance(capacity,WorkerCapacity):raise TypeError("Expected capacity")
        self.capacity=capacity;self._leases={};self._lock=RLock()

    def running(self):
        with self._lock:return sum(self._leases.values())

    def available(self):
        with self._lock:return self.capacity.available(self.running())

    def acquire(self,slots=1):
        import secrets
        if type(slots) is not int or slots<1:raise ValueError("Invalid slots")
        with self._lock:
            if slots>self.available():return None
            token=secrets.token_hex(16)
            while token in self._leases:token=secrets.token_hex(16)
            self._leases[token]=slots
            return token

    def release(self,token):
        with self._lock:return self._leases.pop(token,None) is not None

    def resize(self,capacity):
        if not isinstance(capacity,WorkerCapacity):raise TypeError("Expected capacity")
        with self._lock:
            if capacity.usable()<self.running():raise RuntimeError("Capacity below reservations")
            self.capacity=capacity
            return capacity

    def require_acquire(self,slots=1):
        token=self.acquire(slots)
        if token is None:raise RuntimeError("Insufficient worker capacity")
        return token

    def lease(self,slots=1):
        from contextlib import contextmanager
        @contextmanager
        def scope():
            token=self.require_acquire(slots)
            try:yield token
            finally:self.release(token)
        return scope()

    def execute(self,callback,*args,slots=1,**kwargs):
        from .orm_tools import sync_call
        with self.lease(slots):return sync_call(callback,*args,**kwargs)

    def report(self):
        with self._lock:
            return {**self.capacity.as_dict(),"running":self.running(),"available":self.available(),"reservations":len(self._leases)}

    def owns(self,token):
        with self._lock:return token in self._leases

def owner_capacity_pool(capacity):
    return {'pool':CapacityReservations(capacity),'owners':{}}

def owner_capacity_validate(owner):
    if not isinstance(owner,str) or not 1<=len(owner)<=200 or not owner.strip():raise ValueError('Invalid owner')
    return owner

def owner_capacity_acquire(state,owner,slots=1):
    owner_capacity_validate(owner);pool=state['pool']
    with pool._lock:
        token=pool.acquire(slots)
        if token is not None:state['owners'][token]=owner
        return token

def owner_capacity_tokens(state,owner):
    owner_capacity_validate(owner)
    with state['pool']._lock:return tuple(k for k,v in state['owners'].items() if v==owner)

def owner_capacity_release(state,owner,token):
    owner_capacity_validate(owner);pool=state['pool']
    with pool._lock:
        if state['owners'].get(token)!=owner:return False
        pool.release(token);del state['owners'][token];return True

def owner_capacity_release_all(state,owner):
    with state['pool']._lock:return sum(owner_capacity_release(state,owner,t) for t in owner_capacity_tokens(state,owner))

def owner_capacity_usage(state,owner):
    pool=state['pool']
    with pool._lock:return sum(pool._leases[t] for t in owner_capacity_tokens(state,owner))

def owner_capacity_transfer(state,owner,token,new_owner):
    owner_capacity_validate(owner);owner_capacity_validate(new_owner)
    with state['pool']._lock:
        if state['owners'].get(token)!=owner:raise PermissionError('Lease owner mismatch')
        state['owners'][token]=new_owner
        return token

def owner_capacity_report(state):
    pool=state['pool']
    with pool._lock:return {**pool.report(),'owners':{owner:owner_capacity_usage(state,owner) for owner in sorted(set(state['owners'].values()))}}

def owner_capacity_scope(state,owner,slots=1):
    from contextlib import contextmanager
    @contextmanager
    def scope():
        token=owner_capacity_acquire(state,owner,slots)
        if token is None:raise RuntimeError('Insufficient capacity')
        try:yield token
        finally:owner_capacity_release(state,owner,token)
    return scope()


def owner_capacity_resize(state,owner,token,slots):
    """Resize an existing reservation atomically, without releasing its token."""
    owner_capacity_validate(owner)
    if type(slots) is not int or slots<1:
        raise ValueError("Invalid slots")
    pool=state["pool"]
    with pool._lock:
        if state["owners"].get(token)!=owner or token not in pool._leases:
            raise PermissionError("Lease owner mismatch")
        current=pool._leases[token]
        if slots-current>pool.available():
            return False
        pool._leases[token]=slots
        return True


def owner_capacity_compare_resize(state,owner,token,expected,slots):
    """Apply a resize only when the reservation still has the expected size."""
    owner_capacity_validate(owner)
    if type(expected) is not int or expected<1 or type(slots) is not int or slots<1:
        raise ValueError("Invalid slots")
    pool=state["pool"]
    with pool._lock:
        if state["owners"].get(token)!=owner or token not in pool._leases:
            raise PermissionError("Lease owner mismatch")
        if pool._leases[token]!=expected:
            return False
        return owner_capacity_resize(state,owner,token,slots)
