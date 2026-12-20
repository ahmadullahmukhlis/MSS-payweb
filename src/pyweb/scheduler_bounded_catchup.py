"""Plan missed epoch slots without running tasks or claiming distributed leases."""
from dataclasses import dataclass
from .scheduler_deterministic_jitter import jittered_slot

@dataclass(frozen=True)
class CatchupPlan:
    slots: tuple
    skipped: int
    next_slot: int

def catchup_plan(name, *, last_slot, now, period, maximum=10, jitter=1, strategy="latest"):
    if not isinstance(name,str) or not name or len(name)>128:
        raise ValueError("Invalid task name")
    if any(type(x) is not int for x in (last_slot,now,period,maximum,jitter)) or not 0<=last_slot<=now<=2**63-1 or not 1<=period<=86400 or not 1<=maximum<=1000 or not 1<=jitter<=period:
        raise ValueError("Invalid slot policy")
    if strategy not in ("latest","oldest"):
        raise ValueError("Unknown catch-up strategy")
    count=(now-last_slot)//period
    if count and jittered_slot(name,last_slot+count*period,jitter)>now:
        count-=1
    take=min(count,maximum)
    offset=count-take if strategy=="latest" else 0
    slots=tuple(last_slot+i*period for i in range(offset+1,offset+take+1))
    return CatchupPlan(slots,count-take,last_slot+(count+1)*period)
