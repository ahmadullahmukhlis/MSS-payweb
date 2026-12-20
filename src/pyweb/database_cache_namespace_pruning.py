from sqlalchemy import select,delete
from .distributed import CacheEntry
import time

def prune_namespace(cache,*,limit=500,clock=time.time):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
    prefix=cache.namespace+":"
    now=int(clock())
    with cache.db.transaction() as s:
        conditions=(CacheEntry.key.startswith(prefix,autoescape=True),CacheEntry.expires<=now)
        keys=list(s.scalars(select(CacheEntry.key).where(*conditions).order_by(CacheEntry.expires,CacheEntry.key).limit(limit)))
        if not keys:return 0
        return s.execute(delete(CacheEntry).where(CacheEntry.key.in_(keys),*conditions)).rowcount

def validate_cutoff(before,limit):
    if type(before) is not int or before<0 or type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid pruning bounds")
    return before,limit

def namespace_prefix(cache):
    name=cache.namespace
    if not isinstance(name,str) or not name or len(name)>200 or any(ord(c)<32 for c in name):raise ValueError("Invalid namespace")
    return name+":"

def validate_keys(cache,keys):
    prefix=namespace_prefix(cache)
    if not isinstance(keys,(tuple,list)) or len(keys)>1000 or any(not isinstance(k,str) or not k.startswith(prefix) for k in keys) or len(set(keys))!=len(keys):raise ValueError("Invalid pruning selection")
    return tuple(keys)

def preview_expired(cache,*,before,limit=500,actor,authorize):
    validate_cutoff(before,limit);prefix=namespace_prefix(cache)
    if actor is None or not callable(authorize) or authorize(actor,cache.namespace,"preview") is not True:raise PermissionError("Pruning denied")
    with cache.db.transaction() as s:
        rows=tuple(s.scalars(select(CacheEntry.key).where(CacheEntry.key.startswith(prefix,autoescape=True),CacheEntry.expires<=before).order_by(CacheEntry.expires,CacheEntry.key).limit(limit)))
    return {"namespace":cache.namespace,"before":before,"keys":validate_keys(cache,rows)}

def validate_preview(cache,preview):
    if not isinstance(preview,dict) or set(preview)!={"namespace","before","keys"} or preview["namespace"]!=cache.namespace:raise ValueError("Invalid preview")
    keys=validate_keys(cache,preview["keys"]);validate_cutoff(preview["before"],max(1,len(keys)))
    return {**preview,"keys":keys}

def preview_report(cache,preview):
    row=validate_preview(cache,preview)
    return {"namespace":row["namespace"],"selected":len(row["keys"]),"before":row["before"]}

def execute_preview(cache,preview,*,actor,authorize,confirmed):
    row=validate_preview(cache,preview)
    if confirmed is not True or actor is None or not callable(authorize) or authorize(actor,cache.namespace,"delete") is not True:raise PermissionError("Pruning denied")
    if not row["keys"]:return {"selected":0,"deleted":0}
    with cache.db.transaction() as s:
        count=s.execute(delete(CacheEntry).where(CacheEntry.key.in_(row["keys"]),CacheEntry.key.startswith(namespace_prefix(cache),autoescape=True),CacheEntry.expires<=row["before"])).rowcount
    return {"selected":len(row["keys"]),"deleted":count}

def prune_result(result):
    a,b=result["selected"],result["deleted"]
    if type(a) is not int or type(b) is not int or not 0<=b<=a:raise ValueError("Invalid result")
    return {**result,"skipped":a-b}

def require_complete(result):
    row=prune_result(result)
    if row["skipped"]:raise RuntimeError("Prune incomplete")
    return row

def execute_report(cache,preview,**options):
    return prune_result(execute_preview(cache,preview,**options))
