"""Summarize sampled request query counts without exposing SQL or request bodies."""
import time
from sqlalchemy import select,func,case
from .request_diagnostics import RequestEntry
from .orm_tools import sync_call

def query_budget(db,actor,route,authorize,*,threshold=20,minutes=60,now=None):
    if not isinstance(route,str) or not 1<=len(route)<=255:raise ValueError("Invalid route")
    if not callable(authorize) or actor is None or sync_call(authorize,actor,route) is not True:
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

def validate_route_budgets(budgets,*,limit=100):
    if type(limit) is not int or not 1<=limit<=500 or not isinstance(budgets,dict) or len(budgets)>limit: raise ValueError('Invalid route selection')
    if any(not isinstance(r,str) or not 1<=len(r)<=255 or type(t) is not int or not 0<=t<=1000000 for r,t in budgets.items()): raise ValueError('Invalid route budget')
    return dict(budgets)

def authorize_budget_routes(actor,budgets,authorize):
    if actor is None or not callable(authorize): raise PermissionError('Route diagnostics denied')
    values=validate_route_budgets(budgets)
    if any(sync_call(authorize,actor,r) is not True for r in values): raise PermissionError('Route diagnostics denied')
    return values

def query_budget_batch(db,actor,budgets,authorize,*,minutes=60,now=None):
    values=authorize_budget_routes(actor,budgets,authorize)
    stamp=int(time.time()) if now is None else now
    if type(minutes) is not int or not 1<=minutes<=1440 or type(stamp) is not int or not 0<=stamp<2**63:
        raise ValueError("Invalid report window")
    result={route:{"requests":0,"queries":0,"maximum":None,"over_budget":0,"average":None}
            for route in values}
    if not values:
        return result
    threshold=case(values,value=RequestEntry.route,else_=0)
    stmt=select(RequestEntry.route,func.count(),func.sum(RequestEntry.queries),
                func.max(RequestEntry.queries),
                func.sum(case((RequestEntry.queries>threshold,1),else_=0))).where(
        RequestEntry.route.in_(values),RequestEntry.recorded>stamp-minutes*60,
        RequestEntry.recorded<=stamp,RequestEntry.incomplete.is_(False)
    ).group_by(RequestEntry.route)
    with db.transaction() as session:
        for route,count,total,maximum,over in session.execute(stmt):
            result[route]={"requests":count,"queries":int(total or 0),"maximum":maximum,
                           "over_budget":int(over or 0),"average":round(total/count,2) if count else None}
    return result

def budget_violation_rate(report):
    n=report['requests'];over=report['over_budget']
    if type(n) is not int or type(over) is not int or not 0<=over<=n: raise ValueError('Invalid report')
    return over/n if n else None

def budget_health(report,*,maximum_rate=.05,minimum_requests=1):
    if type(maximum_rate) not in (int,float) or not 0<=maximum_rate<=1 or type(minimum_requests) is not int or minimum_requests<1: raise ValueError('Invalid health policy')
    rate=budget_violation_rate(report)
    return None if report['requests']<minimum_requests else rate<=maximum_rate

def budget_rank(reports):
    return tuple(sorted(reports,key=lambda r:(-reports[r]['over_budget'],-reports[r]['queries'],r)))

def budget_totals(reports):
    rows=tuple(reports.values()); requests=sum(r['requests'] for r in rows); queries=sum(r['queries'] for r in rows); over=sum(r['over_budget'] for r in rows)
    return {'requests':requests,'queries':queries,'over_budget':over,'average':queries/requests if requests else None,'violation_rate':over/requests if requests else None}

def budget_regression(baseline,current):
    old=budget_violation_rate(baseline); new=budget_violation_rate(current)
    return {'rate_delta':None if old is None or new is None else new-old,'average_delta':None if baseline['average'] is None or current['average'] is None else current['average']-baseline['average']}

def budget_require_healthy(reports,**policy):
    bad=tuple(r for r,v in reports.items() if budget_health(v,**policy) is False)
    if bad: raise RuntimeError('Query budget violations: '+', '.join(bad))
    return reports

def query_budget_audit(db,actor,budgets,authorize,*,minutes=60,now=None,maximum_rate=.05,minimum_requests=1):
    reports=query_budget_batch(db,actor,budgets,authorize,minutes=minutes,now=now)
    return {'routes':reports,'totals':budget_totals(reports),'rank':budget_rank(reports),'health':{r:budget_health(v,maximum_rate=maximum_rate,minimum_requests=minimum_requests) for r,v in reports.items()}}


def budget_readiness(reports,*,maximum_rate=.05,minimum_requests=1):
    """Separate violating routes from those lacking sufficient observations."""
    if not isinstance(reports,dict) or not 1<=len(reports)<=500:
        raise ValueError("Invalid route reports")
    health={}
    for route,report in reports.items():
        if not isinstance(route,str) or not route.startswith("/") or len(route)>255:
            raise ValueError("Invalid route")
        health[route]=budget_health(report,maximum_rate=maximum_rate,minimum_requests=minimum_requests)
    failed=tuple(k for k,v in health.items() if v is False)
    insufficient=tuple(k for k,v in health.items() if v is None)
    return {"ready":not failed and not insufficient,"failed":failed,"insufficient":insufficient,"health":health}


def budget_require_ready(reports,**policy):
    result=budget_readiness(reports,**policy)
    if not result["ready"]:raise RuntimeError("Query budget readiness not established")
    return result
