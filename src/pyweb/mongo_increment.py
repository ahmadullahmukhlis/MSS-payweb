"""Tenant-scoped numeric increments with optimistic version checks."""
import math
from .mongo_store import Documents

def increment(store,identity,version,changes,*,allowed):
    if not isinstance(store,Documents):raise TypeError("Documents required")
    if type(version) is not int or not 0<=version<2**53-1:raise ValueError("Invalid version")
    if not isinstance(allowed,(set,frozenset)) or not allowed<=store.fields:
        raise ValueError("Explicit increment field allowlist required")
    if not isinstance(changes,dict) or not 1<=len(changes)<=16 or not set(changes)<=allowed:
        raise ValueError("Invalid increment fields")
    for value in changes.values():
        if type(value) not in (int,float) or not -10**12<=value<=10**12 or not math.isfinite(value):
            raise ValueError("Invalid increment")
    # Match only existing numeric fields; do not silently create missing values.
    predicate={**store._scope(identity),"version":version,
               **{field:{"$type":"number"} for field in changes}}
    update={"$inc":{**changes,"version":1}}
    return store.collection.update_one(predicate,update).matched_count==1

def increment_value(value):
    if type(value) not in (int,float) or not math.isfinite(value) or not -10**12<=value<=10**12:raise ValueError('Invalid increment')
    return value

def increment_changes(store,changes,*,allowed):
    if not isinstance(store,Documents):raise TypeError('Documents required')
    if not isinstance(allowed,(set,frozenset)) or not allowed<=store.fields or not isinstance(changes,dict) or not 1<=len(changes)<=16 or not set(changes)<=allowed:raise ValueError('Invalid increment fields')
    return {k:increment_value(v) for k,v in changes.items()}

def increment_plan(store,identity,version,changes,*,allowed):
    if type(version) is not int or not 0<=version<2**53-1:raise ValueError('Invalid version')
    rows=increment_changes(store,changes,allowed=allowed)
    return {'predicate':{**store._scope(identity),'version':version,**{k:{'$type':'number'} for k in rows}},'update':{'$inc':{**rows,'version':1}}}

def increment_fields(store,changes,*,allowed):
    return tuple(increment_changes(store,changes,allowed=allowed))

def increment_merge(store,left,right,*,allowed):
    a,b=increment_changes(store,left,allowed=allowed),increment_changes(store,right,allowed=allowed)
    return increment_changes(store,{k:a.get(k,0)+b.get(k,0) for k in dict.fromkeys((*a,*b))},allowed=allowed)

def increment_reverse(store,changes,*,allowed):
    return {k:-v for k,v in increment_changes(store,changes,allowed=allowed).items()}

def increment_preview(store,current,changes,*,allowed):
    if not isinstance(current,dict):raise ValueError('Expected current values')
    rows=increment_changes(store,changes,allowed=allowed)
    return {k:increment_value(increment_value(current[k])+v) for k,v in rows.items()}

def increment_digest(store,identity,version,changes,*,allowed):
    import hashlib,json
    return hashlib.sha256(json.dumps(increment_plan(store,identity,version,changes,allowed=allowed),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def increment_confirmed(store,identity,version,changes,*,allowed,expected):
    import hmac
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(expected,increment_digest(store,identity,version,changes,allowed=allowed)):raise ValueError('Increment plan changed')
    return increment(store,identity,version,changes,allowed=allowed)

def increment_or_fail(store,identity,version,changes,*,allowed):
    if not increment(store,identity,version,changes,allowed=allowed):raise RuntimeError('Version conflict or missing numeric field')
    return version+1
