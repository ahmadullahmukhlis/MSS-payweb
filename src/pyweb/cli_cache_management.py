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
