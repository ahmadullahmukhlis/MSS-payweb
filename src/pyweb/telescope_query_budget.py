"""Summarize sampled request query counts without exposing SQL or request bodies."""
import time
from sqlalchemy import select,func,case
from .request_diagnostics import RequestEntry

def query_budget(db,actor,route,authorize,*,threshold=20,minutes=60,now=None):
    if not isinstance(route,str) or not 1<=len(route)<=255:raise ValueError("Invalid route")
    if not callable(authorize) or actor is None or authorize(actor,route) is not True:
        raise PermissionError("Route diagnostics denied")
    if type(threshold) is not int or not 0<=threshold<=1000000 or type(minutes) is not int or not 1<=minutes<=1440:
        raise ValueError("Invalid budget")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0:raise ValueError("Invalid timestamp")
    with db.transaction() as s:
        count,total,maximum,over=s.execute(select(func.count(),func.sum(RequestEntry.queries),func.max(RequestEntry.queries),func.sum(case((RequestEntry.queries>threshold,1),else_=0))).where(
            RequestEntry.route==route,RequestEntry.recorded>stamp-minutes*60,
            RequestEntry.recorded<=stamp,RequestEntry.incomplete.is_(False))).one()
    return {"requests":count,"queries":int(total or 0),"maximum":maximum,"over_budget":int(over or 0),
            "average":round(total/count,2) if count else None}
