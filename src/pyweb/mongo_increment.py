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

def increment_batch_entries(store,entries,*,allowed,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=500:raise ValueError('Invalid batch limit')
    rows=tuple(islice(entries,maximum+1));seen=set();result=[]
    if len(rows)>maximum:raise ValueError('Increment budget exceeded')
    for identity,version,changes in rows:
        if identity in seen:raise ValueError('Repeated identity')
        plan=increment_plan(store,identity,version,changes,allowed=allowed);seen.add(identity)
        result.append({'id':identity,'version':version,'plan':plan})
    return tuple(result)

def increment_batch_digest(store,entries,*,allowed,maximum=100):
    import hashlib,json
    rows=increment_batch_entries(store,entries,allowed=allowed,maximum=maximum)
    return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def increment_batch_authorize(rows,*,actor,authorize):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,row['id'],tuple(row['plan']['update']['$inc'].keys()-{'version'})) is not True for row in rows):raise PermissionError('Increment denied')
    return rows

def increment_batch_execute(store,entries,*,allowed,actor,authorize,maximum=100,stop_on_conflict=False):
    if type(stop_on_conflict) is not bool:raise ValueError('Invalid conflict policy')
    rows=increment_batch_entries(store,entries,allowed=allowed,maximum=maximum);increment_batch_authorize(rows,actor=actor,authorize=authorize);result=[];stopped=False
    for row in rows:
        if stopped:result.append({'id':row['id'],'status':'skipped'});continue
        plan=row['plan'];ok=store.collection.update_one(plan['predicate'],plan['update']).matched_count==1
        result.append({'id':row['id'],'status':'updated' if ok else 'conflict','version':row['version']+1 if ok else None});stopped=not ok and stop_on_conflict
    return tuple(result)

def increment_batch_confirmed(store,entries,*,allowed,actor,authorize,expected,maximum=100,stop_on_conflict=False):
    import hmac
    rows=tuple(entries) if isinstance(entries,(tuple,list)) else None
    if rows is None or not isinstance(expected,str) or not hmac.compare_digest(increment_batch_digest(store,rows,allowed=allowed,maximum=maximum),expected):raise ValueError('Increment plan changed')
    return increment_batch_execute(store,rows,allowed=allowed,actor=actor,authorize=authorize,maximum=maximum,stop_on_conflict=stop_on_conflict)

def increment_batch_summary(results):
    from collections import Counter
    return dict(Counter(r['status'] for r in results))

def increment_batch_conflicts(results):
    return tuple(r['id'] for r in results if r['status']=='conflict')

def increment_batch_versions(results):
    return {r['id']:r['version'] for r in results if r['status']=='updated'}

def increment_batch_require_complete(results):
    if any(r['status']!='updated' for r in results):raise RuntimeError('Increment batch incomplete; successful updates are not rolled back')
    return increment_batch_versions(results)

def increment_batch_preflight(store,entries,*,allowed,actor,authorize,maximum=100):
    rows=increment_batch_entries(store,entries,allowed=allowed,maximum=maximum);increment_batch_authorize(rows,actor=actor,authorize=authorize)
    return tuple({'id':row['id'],'version':row['version'],'fields':tuple(sorted(set(row['plan']['update']['$inc'])-{'version'}))} for row in rows)
