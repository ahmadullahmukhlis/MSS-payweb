import hashlib,json
from datetime import datetime, timezone
def scheduled_run_key(name,instant,*,namespace="default"):
    if any(not isinstance(v,str) or not v or len(v)>256 for v in (name,namespace)): raise ValueError("Invalid schedule identity")
    if not isinstance(instant,datetime) or instant.utcoffset() is None: raise ValueError("Timezone required")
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
    completed_keys=set(keys)
    return tuple(v for k,v in rows.items() if k not in completed_keys)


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

def run_identity_inventory_digest(documents):
    rows=run_identity_index(documents)
    return hashlib.sha256(json.dumps([rows[k] for k in sorted(rows)],sort_keys=True).encode()).hexdigest()

def run_identity_inventory_verify(documents,digest):
    import hmac
    rows=run_identity_index(documents)
    if not isinstance(digest,str) or not hmac.compare_digest(run_identity_inventory_digest(rows.values()),digest):raise ValueError('Inventory mismatch')
    return rows

def run_identity_due(documents,now):
    from datetime import datetime
    if not isinstance(now,datetime) or now.utcoffset() is None:raise ValueError('Aware clock required')
    return tuple(v for v in run_identity_index(documents).values() if datetime.fromisoformat(v['instant'])<=now)

def run_identity_due_pending(documents,completed,now):
    return run_identity_due(run_identity_pending(documents,completed),now)

def run_identity_due_plan(documents,completed,now,*,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError('Invalid budget')
    due=sorted(run_identity_due_pending(documents,completed,now),key=lambda v:(datetime.fromisoformat(v['instant']),v['key']))
    return {'dispatch':tuple(due[:maximum]),'remaining':len(due[maximum:])}

def run_identity_require_namespace(documents,namespace):
    rows=run_identity_index(documents)
    if not isinstance(namespace,str) or not namespace or any(v['namespace']!=namespace for v in rows.values()):raise ValueError('Namespace mismatch')
    return tuple(rows.values())

def run_identity_dispatch_due(documents,completed,now,claim,dispatch,*,maximum=100):
    from .orm_tools import sync_call
    if not callable(claim) or not callable(dispatch):raise TypeError('Expected callbacks')
    plan=run_identity_due_plan(documents,completed,now,maximum=maximum);out=[]
    for row in plan['dispatch']:
        if sync_call(claim,row['key']) is True:
            out.append({'key':row['key'],'result':sync_call(dispatch,row)})
    return {'results':tuple(out),'remaining':plan['remaining']}

def run_identity_require_retained(before,after):
    r=run_identity_changes(before,after)
    if r['removed']:raise ValueError('Run inventory removed')
    return r

def run_identity_completed_report(documents,completed):
    rows=run_identity_index(documents);pending=run_identity_pending(rows.values(),completed)
    return {'total':len(rows),'pending':len(pending),'completed':len(rows)-len(pending)}

def run_identity_require_complete(documents,completed):
    r=run_identity_completed_report(documents,completed)
    if r['pending']:raise RuntimeError('Runs pending')
    return r


async def run_identity_dispatch_async(documents,completed,now,claim,dispatch,*,maximum=100,
                                      on_outcome=None,stop_on_unknown=True):
    """Submit due identities in order using a caller-provided atomic claim.

    A failed submission after a claim is uncertain, not automatically retried
    or released. Cancellation propagates; durable recovery belongs to the
    implementation of the claim and dispatch callbacks.
    """
    import inspect
    if (not callable(claim) or not callable(dispatch)
            or on_outcome is not None and not callable(on_outcome)
            or type(stop_on_unknown) is not bool):
        raise ValueError("Invalid dispatch policy")
    plan=run_identity_due_plan(documents,completed,now,maximum=maximum)
    results=[]
    async def invoke(callback,*args):
        result=callback(*args)
        return await result if inspect.isawaitable(result) else result
    for row in plan["dispatch"]:
        key=row["key"]
        decision=await invoke(claim,key)
        if type(decision) is not bool:
            raise TypeError("Expected boolean claim")
        if not decision:
            result={"key":key,"status":"unclaimed"}
        else:
            try:
                submitted=await invoke(dispatch,dict(row))
            except Exception as exc:
                result={"key":key,"status":"unknown","error_type":type(exc).__name__}
            else:
                result={"key":key,"status":"submitted","result":submitted}
        results.append(result)
        if on_outcome is not None:
            await invoke(on_outcome,dict(result))
        if stop_on_unknown and result["status"]=="unknown":
            break
    return {"results":tuple(results),
            "remaining":plan["remaining"]+len(plan["dispatch"])-len(results)}
