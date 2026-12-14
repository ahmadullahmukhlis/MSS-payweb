"""Historical request indicators from privacy-preserving diagnostics."""
from dataclasses import dataclass
import time
from sqlalchemy import select,func,case
from .request_diagnostics import RequestEntry

@dataclass(frozen=True)
class Policy:
    minimum:int=20
    max_error_basis_points:int=100
    slow_ms:int=1000
    max_slow_basis_points:int=500
    def __post_init__(self):
        for name,low,high in (("minimum",1,1000000),("max_error_basis_points",0,10000),
            ("slow_ms",1,3600000),("max_slow_basis_points",0,10000)):
            value=getattr(self,name)
            if type(value) is not int or not low<=value<=high:raise ValueError("Invalid alert policy")

def evaluate(db,*,minutes=15,policy=Policy(),now=None):
    if type(minutes) is not int or not 1<=minutes<=1440 or not isinstance(policy,Policy):raise ValueError("Invalid window or policy")
    now=int(time.time()) if now is None else now
    if type(now) is not int or now<0:raise ValueError("Invalid clock")
    row=RequestEntry
    error=case((row.status>=500,1),else_=0)
    slow=case((row.duration_ms>=policy.slow_ms,1),else_=0)
    incomplete=case((row.incomplete.is_(True),1),else_=0)
    stmt=select(func.count(),func.sum(error),func.sum(slow),func.sum(incomplete)).where(
        row.recorded>now-minutes*60,row.recorded<=now)
    with db.transaction() as s: values=s.execute(stmt).one()
    total,errors,slow_count,unfinished=(int(v or 0) for v in values)
    alerts=[]
    if total>=policy.minimum:
        if errors*10000>total*policy.max_error_basis_points:alerts.append("error-rate")
        if slow_count*10000>total*policy.max_slow_basis_points:alerts.append("slow-rate")
    def rate(value):return value*10000//total if total else None
    return {"minutes":minutes,"samples":total,"errors":errors,"slow":slow_count,
        "incomplete":unfinished,"error_basis_points":rate(errors),"slow_basis_points":rate(slow_count),
        "sufficient_samples":total>=policy.minimum,"alerts":alerts}
