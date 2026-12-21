import hashlib,json
from datetime import timezone
def scheduled_run_key(name,instant,*,namespace="default"):
    if any(not isinstance(v,str) or not v or len(v)>256 for v in (name,namespace)): raise ValueError("Invalid schedule identity")
    if instant.utcoffset() is None: raise ValueError("Timezone required")
    data=json.dumps([namespace,name,instant.astimezone(timezone.utc).isoformat()],ensure_ascii=True,separators=(",",":"))
    return hashlib.sha256(data.encode("ascii")).hexdigest()


def scheduled_run_keys(name,instants,*,namespace="default"):
    from itertools import islice
    items=tuple(islice(instants,1001))
    if len(items)>1000:raise ValueError("Schedule inventory exceeds limit")
    keys=tuple(scheduled_run_key(name,instant,namespace=namespace) for instant in items)
    if len(set(keys))!=len(keys):raise ValueError("Duplicate scheduled instants")
    return keys


def run_identity(name,instant,*,namespace='default'):
    key=scheduled_run_key(name,instant,namespace=namespace)
    return {'name':name,'namespace':namespace,'instant':instant.astimezone(timezone.utc).isoformat(),'key':key}


def parse_run_identity(document):
    from datetime import datetime
    if not isinstance(document,dict) or set(document)!={'name','namespace','instant','key'} or not isinstance(document['instant'],str) or len(document['instant'])>64: raise ValueError('Invalid identity')
    row=run_identity(document['name'],datetime.fromisoformat(document['instant']),namespace=document['namespace'])
    if row!=document: raise ValueError('Invalid identity digest or canonical form')
    return row


def run_identity_json(name,instant,**options):
    return json.dumps(run_identity(name,instant,**options),sort_keys=True,separators=(',',':'))


def run_identity_from_json(raw):
    if not isinstance(raw,str) or len(raw)>8192: raise ValueError('Invalid identity JSON')
    def pairs(items):
        result={}
        for k,v in items:
            if k in result: raise ValueError('Duplicate identity field')
            result[k]=v
        return result
    return parse_run_identity(json.loads(raw,object_pairs_hook=pairs))


def run_identity_batch(name,instants,*,namespace='default'):
    from itertools import islice
    rows=tuple(islice(instants,1001));scheduled_run_keys(name,rows,namespace=namespace)
    return tuple(run_identity(name,v,namespace=namespace) for v in rows)


def run_identity_index(documents):
    from itertools import islice
    rows=tuple(islice(documents,1001));result={}
    if len(rows)>1000: raise ValueError('Identity budget exceeded')
    for value in rows:
        row=parse_run_identity(value)
        if row['key'] in result: raise ValueError('Duplicate identity')
        result[row['key']]=row
    return result


def run_identity_pending(documents,completed):
    from itertools import islice
    rows=run_identity_index(documents);keys=tuple(islice(completed,10001))
    if len(keys)>10000 or any(not isinstance(k,str) or len(k)!=64 or any(c not in '0123456789abcdef' for c in k) for k in keys): raise ValueError('Invalid completed keys')
    return tuple(v for k,v in rows.items() if k not in set(keys))


def run_identity_partition(documents):
    groups={}
    for row in run_identity_index(documents).values(): groups.setdefault((row['namespace'],row['name']),[]).append(row)
    return {k:tuple(v) for k,v in groups.items()}


def run_identity_changes(previous,current):
    a,b=map(run_identity_index,(previous,current))
    return {'added':tuple(k for k in b if k not in a),'removed':tuple(k for k in a if k not in b)}


def run_identity_claim(document,claim,dispatch):
    from .orm_tools import sync_call
    if not callable(claim) or not callable(dispatch): raise TypeError('Callbacks required')
    row=parse_run_identity(document)
    if sync_call(claim,row['key']) is not True: return None
    return sync_call(dispatch,row)
