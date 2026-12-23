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

def histogram_validate(report):
    buckets=report['buckets']; total=report['samples']
    if type(total) is not int or total<0 or not isinstance(buckets,list) or not 2<=len(buckets)<=17: raise ValueError('Invalid histogram')
    last=None
    for i,b in enumerate(buckets):
        if b['above_ms']!=last or type(b['requests']) is not int or b['requests']<0: raise ValueError('Invalid bucket')
        upper=b['through_ms']
        if i==len(buckets)-1:
            if upper is not None: raise ValueError('Missing overflow bucket')
        elif type(upper) is not int or upper<=0 or last is not None and upper<=last: raise ValueError('Invalid boundary')
        last=upper
    if sum(b['requests'] for b in buckets)!=total: raise ValueError('Histogram count mismatch')
    return report

def histogram_cumulative(report):
    histogram_validate(report); count=0; result=[]
    for b in report['buckets']:
        count+=b['requests'];result.append({'through_ms':b['through_ms'],'requests':count})
    return result

def histogram_quantile_bucket(report,q):
    from math import ceil,isfinite
    histogram_validate(report)
    if type(q) not in (int,float) or not isfinite(q) or not 0<q<=1: raise ValueError('Invalid quantile')
    if not report['samples']: return None
    rank=ceil(q*report['samples']); count=0
    for bucket in report['buckets']:
        count+=bucket['requests']
        if count>=rank: return dict(bucket)

def histogram_percentiles(report,quantiles=(.5,.95,.99)):
    return {str(q):histogram_quantile_bucket(report,q) for q in quantiles}

def histogram_at_boundary(report,threshold):
    histogram_validate(report)
    for row in histogram_cumulative(report):
        if row['through_ms']==threshold and threshold is not None:return row['requests']
    raise ValueError('Threshold must match a bucket boundary')

def histogram_slo(report,threshold,*,target=.99):
    if type(target) not in (int,float) or not 0<target<=1: raise ValueError('Invalid target')
    within=histogram_at_boundary(report,threshold); total=report['samples']; rate=within/total if total else None
    return {'within':within,'total':total,'rate':rate,'passed':None if rate is None else rate>=target}

def histogram_merge(reports):
    rows=tuple(reports)
    if not rows or len(rows)>100: raise ValueError('Invalid histogram selection')
    for row in rows: histogram_validate(row)
    shape=[(b['above_ms'],b['through_ms']) for b in rows[0]['buckets']]
    if any([(b['above_ms'],b['through_ms']) for b in r['buckets']]!=shape for r in rows): raise ValueError('Incompatible histogram bounds')
    return {'samples':sum(r['samples'] for r in rows),'buckets':[{'above_ms':a,'through_ms':b,'requests':sum(r['buckets'][i]['requests'] for r in rows)} for i,(a,b) in enumerate(shape)]}

def histogram_overflow(report):
    histogram_validate(report)
    return report['buckets'][-1]['requests']

def route_histograms(db,actor,routes,authorize,**options):
    if isinstance(routes,str): raise ValueError('Expected route selection')
    routes=tuple(dict.fromkeys(routes))
    if len(routes)>100 or actor is None or not callable(authorize) or any(authorize(actor,r) is not True for r in routes): raise PermissionError('Route denied')
    return {route:latency_histogram(db,actor,route,authorize,**options) for route in routes}

def latency_slo_report(db,actor,routes,authorize,*,threshold,target=.99,**options):
    options.setdefault('bounds',(threshold,))
    return {route:histogram_slo(report,threshold,target=target) for route,report in route_histograms(db,actor,routes,authorize,**options).items()}
