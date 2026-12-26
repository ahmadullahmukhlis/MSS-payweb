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

def slo_validate(report):
    if not isinstance(report,dict) or set(report)!={"samples","good","bad","allowed_bad","remaining_bad","met","success_basis_points"}: raise ValueError("Invalid SLO report")
    if any(type(report[k]) is not int or report[k]<0 for k in ("samples","good","bad","allowed_bad")) or report["good"]+report["bad"]!=report["samples"] or report["allowed_bad"]>report["samples"] or type(report["remaining_bad"]) is not int or report["remaining_bad"]!=report["allowed_bad"]-report["bad"] or report["met"] is not None and type(report["met"]) is not bool: raise ValueError("Invalid SLO counts")
    expected=report["good"]*10000//report["samples"] if report["samples"] else None
    if report["success_basis_points"]!=expected or expected is None and report["met"] is not None: raise ValueError("Invalid success rate")
    return dict(report)

def slo_error_rate(report):
    row=slo_validate(report)
    return row["bad"]/row["samples"] if row["samples"] else None

def slo_budget_consumption(report):
    row=slo_validate(report)
    return row["bad"]/row["allowed_bad"] if row["allowed_bad"] else (None if row["bad"] else 0.0)

def slo_burn_rate(report,target_basis_points):
    if type(target_basis_points) is not int or not 1<=target_basis_points<10000: raise ValueError("Invalid target")
    rate=slo_error_rate(report)
    return None if rate is None else rate*10000/(10000-target_basis_points)

def slo_compare(before,after):
    a,b=map(slo_validate,(before,after))
    x,y=a["success_basis_points"],b["success_basis_points"]
    return {"sample_delta":b["samples"]-a["samples"],"bad_delta":b["bad"]-a["bad"],"success_delta":None if x is None or y is None else y-x}

def slo_require_met(report):
    row=slo_validate(report)
    if row["met"] is not True: raise RuntimeError("SLO unmet or insufficient samples")
    return row

def slo_route_batch(db,routes,*,actor,authorize,now=None,minutes=60,latency_ms=500,
                    target_basis_points=9900,method=None,minimum_samples=1):
    from .orm_tools import sync_call
    if (not isinstance(routes,(list,tuple)) or not 1<=len(routes)<=100
            or any(not isinstance(v,str) or not v.startswith("/") or len(v)>255
                   or any(ord(c)<32 or ord(c)==127 for c in v) for v in routes)
            or len(set(routes))!=len(routes)):
        raise ValueError("Invalid routes")
    routes=tuple(routes)
    for value,low,high in ((minutes,1,1440),(latency_ms,1,3600000),
                           (target_basis_points,1,10000),(minimum_samples,1,1000000)):
        if type(value) is not int or not low<=value<=high:raise ValueError("Invalid SLO parameters")
    if method is not None and method not in METHODS:raise ValueError("Invalid HTTP method")
    end=int(time.time()) if now is None else now
    if type(end) is not int or not 0<=end<2**63:raise ValueError("Invalid end time")
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,v) is not True for v in routes):
        raise PermissionError("SLO access denied")
    bad=(RequestEntry.status>=500) | RequestEntry.incomplete.is_(True) | (RequestEntry.duration_ms>latency_ms)
    stmt=select(RequestEntry.route,func.count(),func.sum(case((bad,1),else_=0))).where(
        RequestEntry.route.in_(routes),RequestEntry.recorded>end-minutes*60,RequestEntry.recorded<=end)
    if method is not None:stmt=stmt.where(RequestEntry.method==method)
    with db.transaction() as s:
        counts={route:(total,int(failures or 0)) for route,total,failures in s.execute(stmt.group_by(RequestEntry.route))}
    result={}
    for route in routes:
        total,failures=counts.get(route,(0,0))
        good=total-failures
        allowed=total*(10000-target_basis_points)//10000
        result[route]={"samples":total,"good":good,"bad":failures,"allowed_bad":allowed,
            "remaining_bad":allowed-failures,"met":None if total<minimum_samples else good*10000>=total*target_basis_points,
            "success_basis_points":None if not total else good*10000//total}
    return result

def slo_route_summary(reports):
    if not isinstance(reports,dict) or not 1<=len(reports)<=100: raise ValueError("Invalid reports")
    rows={k:slo_validate(v) for k,v in reports.items()}
    return {"routes":len(rows),"samples":sum(v["samples"] for v in rows.values()),"failed":tuple(k for k,v in rows.items() if v["met"] is False),"insufficient":tuple(k for k,v in rows.items() if v["met"] is None)}

def slo_route_gate(db,routes,**policy):
    rows=slo_route_batch(db,routes,**policy)
    for v in rows.values(): slo_require_met(v)
    return rows

def slo_window_comparison(db,*,route,minutes=60,now=None,**policy):
    if type(minutes) is not int or not 1<=minutes<=1440: raise ValueError("Invalid window")
    end=int(time.time()) if now is None else now
    if type(end) is not int or end<minutes*60: raise ValueError("Invalid end time")
    before=request_slo(db,route=route,minutes=minutes,now=end-minutes*60,**policy)
    after=request_slo(db,route=route,minutes=minutes,now=end,**policy)
    return {"before":before,"after":after,"change":slo_compare(before,after)}


def slo_validate_target(report,*,target_basis_points,minimum_samples=1):
    """Check supplied counters and decisions against an explicit objective."""
    if type(target_basis_points) is not int or not 1<=target_basis_points<=10000 or type(minimum_samples) is not int or not 1<=minimum_samples<=1000000:
        raise ValueError("Invalid objective")
    row=slo_validate(report)
    total=row["samples"]
    allowed=total*(10000-target_basis_points)//10000
    met=None if total<minimum_samples else row["good"]*10000>=total*target_basis_points
    if row["allowed_bad"]!=allowed or row["met"] is not met:
        raise ValueError("Report does not match objective")
    return row


def slo_require_target(report,**policy):
    return slo_require_met(slo_validate_target(report,**policy))
