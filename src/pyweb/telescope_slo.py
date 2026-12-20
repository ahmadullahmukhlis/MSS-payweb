"""Bounded metadata-only SLO reports for an explicit route and time window."""
import time
from sqlalchemy import select, func, case
from .request_diagnostics import RequestEntry,METHODS

def request_slo(db, *, route, minutes=60, latency_ms=500, target_basis_points=9900, now=None, method=None, minimum_samples=1):
    if not isinstance(route,str) or not route.startswith("/") or not 1<=len(route)<=255 or any(ord(c)<32 or ord(c)==127 for c in route):
        raise ValueError("Route template required")
    for value,low,high in ((minutes,1,1440),(latency_ms,1,3600000),(target_basis_points,1,10000),(minimum_samples,1,1000000)):
        if type(value) is not int or not low<=value<=high:raise ValueError("Invalid SLO parameters")
    if method is not None and method not in METHODS:raise ValueError("Invalid HTTP method")
    end=int(time.time()) if now is None else now
    if type(end) is not int or not 0<=end<2**63:raise ValueError("Invalid end time")
    bad=(RequestEntry.status>=500) | RequestEntry.incomplete.is_(True) | (RequestEntry.duration_ms>latency_ms)
    stmt=select(func.count(),func.sum(case((bad,1),else_=0))).where(
        RequestEntry.route==route,RequestEntry.recorded>end-minutes*60,RequestEntry.recorded<=end)
    if method is not None:stmt=stmt.where(RequestEntry.method==method)
    with db.transaction() as s:total,failures=s.execute(stmt).one()
    failures=int(failures or 0);good=total-failures
    allowed=total*(10000-target_basis_points)//10000
    return {"samples":total,"good":good,"bad":failures,"allowed_bad":allowed,
        "remaining_bad":allowed-failures,"met":None if total<minimum_samples else good*10000>=total*target_basis_points,
        "success_basis_points":None if not total else good*10000//total}
