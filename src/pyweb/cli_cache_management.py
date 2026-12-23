"""Namespace-scoped database cache operator commands."""
import json
import sys
from sqlalchemy import select, func, case
from time import time
from .distributed import DatabaseCache, CacheEntry
from .cli_tables import show_records

def cache_inventory(cache):
    prefix=cache.namespace+":"
    now=time()
    with cache.db.transaction() as session:
        active,expired=session.execute(select(
            func.count(case((CacheEntry.expires>now,1))),
            func.count(case((CacheEntry.expires<=now,1)))
        ).where(func.substr(CacheEntry.key,1,len(prefix))==prefix)).one()
    return {"namespace":cache.namespace,"active":active,"expired":expired,"total":active+expired}

def cache_operation(db,action,*,namespace="default",confirmed=False,limit=500,as_json=False,color_mode=None,stream=None):
    stream=sys.stdout if stream is None else stream
    cache=DatabaseCache(db,namespace)
    if action=="status":
        result=cache_inventory(cache)
    elif action=="clear":
        if not confirmed:raise ValueError("Cache clearing requires --yes")
        result={"namespace":namespace,"removed":cache.clear()}
    elif action=="prune":
        result={"namespace":namespace,**cache.prune_namespace(limit=limit)}
    else:raise ValueError("Unknown cache operation")
    if as_json:print(json.dumps(result),file=stream)
    else:show_records("Database cache",("Metric","Value"),[{"Metric":key,"Value":value} for key,value in result.items()],color_mode=color_mode,stream=stream)
    return 0

def cache_namespace_selection(names):
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=100 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):raise ValueError('Invalid namespace selection')
    for name in names:DatabaseCache(None,name)
    return tuple(names)

def cache_namespace_reports(db,names):
    return {name:cache_inventory(DatabaseCache(db,name)) for name in cache_namespace_selection(names)}

def cache_expiry_buckets(cache,*,thresholds=(60,300,3600),now=None):
    import math
    from sqlalchemy import and_
    if not isinstance(thresholds,(list,tuple)) or not 1<=len(thresholds)<=20 or any(type(v) is not int or not 1<=v<=31536000 for v in thresholds) or tuple(sorted(set(thresholds)))!=tuple(thresholds):raise ValueError('Invalid TTL thresholds')
    stamp=time() if now is None else now
    if type(stamp) not in (int,float) or not math.isfinite(stamp) or stamp<0:raise ValueError('Invalid timestamp')
    prefix=cache.namespace+':';bounds=(0,*thresholds);conditions=[CacheEntry.expires<=stamp,*[and_(CacheEntry.expires>stamp+a,CacheEntry.expires<=stamp+b) for a,b in zip(bounds,bounds[1:])],CacheEntry.expires>stamp+thresholds[-1]]
    with cache.db.transaction() as session:
        values=session.execute(select(*(func.count(case((c,1))) for c in conditions)).where(func.substr(CacheEntry.key,1,len(prefix))==prefix)).one()
    return {'expired':values[0],'thresholds':tuple(thresholds),'active_buckets':tuple(values[1:])}

def cache_prune_budget(*,limit=500,max_batches=10):
    if type(limit) is not int or not 1<=limit<=500 or type(max_batches) is not int or not 1<=max_batches<=100:raise ValueError('Invalid prune budget')
    return {'limit':limit,'max_batches':max_batches}

def cache_prune_bounded(cache,*,limit=500,max_batches=10):
    cache_prune_budget(limit=limit,max_batches=max_batches);removed=0;batches=0;more=True
    for _ in range(max_batches):
        row=cache.prune_namespace(limit=limit);batches+=1;removed+=row['removed'];more=row['more']
        if not more or row['removed']==0:break
    return {'namespace':cache.namespace,'removed':removed,'batches':batches,'more':more}

def cache_prune_namespaces(db,names,**options):
    rows=cache_namespace_selection(names);cache_prune_budget(**options)
    return {name:cache_prune_bounded(DatabaseCache(db,name),**options) for name in rows}

def cache_key_metadata(cache,keys):
    rows=cache._selection(keys)
    if not rows:return {}
    now=time()
    with cache.db.transaction() as s:
        found=dict(s.execute(select(CacheEntry.key,CacheEntry.expires).where(CacheEntry.key.in_(rows.values()))).all())
    return {key:{'state':'missing' if full not in found else 'active' if found[full]>now else 'expired','ttl_seconds':max(0,found[full]-now) if full in found else None} for key,full in rows.items()}

def cache_require_active(cache,keys):
    rows=cache_key_metadata(cache,keys)
    if any(v['state']!='active' for v in rows.values()):raise LookupError('Cache entry unavailable')
    return rows

def cache_report_summary(reports):
    if not isinstance(reports,dict) or any(not isinstance(v,dict) or any(type(v.get(k)) is not int or v[k]<0 for k in ('active','expired','total')) or v['total']!=v['active']+v['expired'] for v in reports.values()):raise ValueError('Invalid cache reports')
    return {k:sum(v[k] for v in reports.values()) for k in ('active','expired','total')}

def cache_expired_ratio(report):
    totals=cache_report_summary({'namespace':report})
    return totals['expired']/totals['total'] if totals['total'] else 0.0
