"""Bounded route latency metrics from retained request diagnostics."""
import time
from sqlalchemy import select,func,case
from .request_diagnostics import RequestEntry
def latency_histogram(db,actor,route,authorize,*,bounds=(100,250,500,1000,5000),minutes=60,now=None):
    if not isinstance(route,str) or not 1<=len(route)<=255 or not callable(authorize):raise ValueError("Invalid route or policy")
    if actor is None or authorize(actor,route) is not True:raise PermissionError("Route denied")
    if not isinstance(bounds,(list,tuple)) or not 1<=len(bounds)<=16 or any(type(v) is not int or not 1<=v<=3600000 for v in bounds) or list(bounds)!=sorted(set(bounds)):
        raise ValueError("Invalid histogram bounds")
    if type(minutes) is not int or not 1<=minutes<=10080:raise ValueError("Invalid window")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0:raise ValueError("Invalid time")
    d=RequestEntry.duration_ms
    metrics=[func.count(),*[func.sum(case((d<=b,1),else_=0)) for b in bounds]]
    with db.transaction() as s:
        count,*counts=s.execute(select(*metrics).where(RequestEntry.route==route,RequestEntry.recorded>stamp-minutes*60,
            RequestEntry.recorded<=stamp,RequestEntry.incomplete.is_(False),d>=0)).one()
    buckets=[];previous=0;lower=None
    for bound,cumulative in zip(bounds,counts):
        n=int(cumulative or 0)
        buckets.append({"above_ms":lower,"through_ms":bound,"requests":n-previous})
        lower=bound;previous=n
    buckets.append({"above_ms":lower,"through_ms":None,"requests":count-previous})
    return {"samples":count,"minutes":minutes,"buckets":buckets}
