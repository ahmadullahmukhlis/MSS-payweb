"""Explicit bounded Meilisearch document deletion."""
from .scout import MeiliEngine,_key
from .orm_tools import sync_call

def delete_documents(engine,principal,identities,authorize):
    if not isinstance(engine,MeiliEngine) or not callable(authorize):
        raise TypeError("Search engine and deletion policy required")
    if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=500:
        raise ValueError("Invalid deletion batch")
    keys=[_key(identity) for identity in identities]
    if len(set(keys))!=len(keys):raise ValueError("Duplicate document identity")
    if principal is None or any(sync_call(authorize,principal,engine.index,key) is not True for key in keys):
        raise PermissionError("Index deletion denied")
    return engine._task(engine._call("POST",f"/indexes/{engine.index}/documents/delete-batch",json=keys))

def deletion_keys(identities):
    if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=500:raise ValueError('Invalid deletion batch')
    keys=tuple(_key(k) for k in identities)
    if len(set(keys))!=len(keys):raise ValueError('Duplicate document identity')
    return keys

def deletion_plan(engine,identities):
    if not isinstance(engine,MeiliEngine):raise TypeError('Expected engine')
    return {'index':engine.index,'identities':deletion_keys(identities)}

def deletion_digest(engine,identities):
    import json,hashlib
    return hashlib.sha256(json.dumps(deletion_plan(engine,identities),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def authorize_deletion(engine,principal,identities,authorize):
    from .orm_tools import sync_call
    plan=deletion_plan(engine,identities)
    if principal is None or not callable(authorize) or any(sync_call(authorize,principal,plan['index'],key) is not True for key in plan['identities']):raise PermissionError('Index deletion denied')
    return plan

def delete_confirmed(engine,principal,identities,authorize,*,expected):
    import hmac
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(expected,deletion_digest(engine,identities)):raise ValueError('Deletion plan changed')
    plan=authorize_deletion(engine,principal,identities,authorize)
    return delete_documents(engine,principal,list(plan['identities']),authorize)

def deletion_batches(identities,*,size=100):
    if type(size) is not int or not 1<=size<=500:raise ValueError('Invalid batch size')
    keys=deletion_keys(identities)
    return tuple(keys[i:i+size] for i in range(0,len(keys),size))

def deletion_missing(requested,completed):
    a,b=deletion_keys(requested),deletion_keys(completed) if completed else ()
    if not set(b)<=set(a):raise ValueError('Unexpected completed identity')
    return tuple(k for k in a if k not in b)

def deletion_report(requested,completed):
    missing=deletion_missing(requested,completed)
    return {'requested':len(requested),'completed':len(requested)-len(missing),'missing':missing}

def delete_batches(engine,principal,identities,authorize,*,size=100):
    plan=authorize_deletion(engine,principal,identities,authorize)
    return tuple(delete_documents(engine,principal,list(batch),authorize) for batch in deletion_batches(plan['identities'],size=size))

def require_deletion_complete(requested,completed):
    report=deletion_report(requested,completed)
    if report['missing']:raise RuntimeError('Deletion incomplete')
    return report


def delete_confirmed_progress(engine,principal,identities,authorize,*,expected,size=100,wait=None,on_progress=None):
    """Submit and acknowledge deletion tasks in order.

    On an ambiguous provider failure, stop instead of automatically retrying.
    Only positively acknowledged task batches are counted as completed.
    """
    import hmac
    identities=deletion_keys(identities)
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(
        expected,deletion_digest(engine,identities)):
        raise ValueError("Deletion plan changed")
    batches=deletion_batches(identities,size=size)
    if (wait is not None and not callable(wait) or on_progress is not None and not callable(on_progress)):
        raise TypeError("Invalid progress callback")
    authorize_deletion(engine,principal,identities,authorize)
    wait=(lambda e,t:e.wait_task(t)) if wait is None else wait
    completed=[]
    tasks=[]
    for batch in batches:
        # Recheck the current policy before each provider mutation.
        try:
            authorize_deletion(engine,principal,batch,authorize)
        except PermissionError as exc:
            return {"completed":tuple(completed),"tasks":tuple(tasks),
                    "pending":tuple(k for k in identities if k not in completed),
                    "uncertain_task":None,"error_type":type(exc).__name__}
        task=None
        try:
            task=engine.delete_documents(list(batch))
            status=sync_call(wait,engine,task)
            if status not in ("succeeded","failed","canceled"):
                raise ValueError("Unconfirmed task state")
        except Exception as exc:
            return {"completed":tuple(completed),"tasks":tuple(tasks),
                    "pending":tuple(k for k in identities if k not in completed),
                    "uncertain_task":task,"error_type":type(exc).__name__}
        tasks.append({"task":task,"status":status})
        if status!="succeeded":
            break
        completed.extend(batch)
        if on_progress is not None:
            try:
                sync_call(on_progress,{"completed":tuple(completed),"task":task})
            except Exception as exc:
                return {"completed":tuple(completed),"tasks":tuple(tasks),
                        "pending":tuple(k for k in identities if k not in completed),
                        "uncertain_task":None,"error_type":type(exc).__name__}
    return {"completed":tuple(completed),"tasks":tuple(tasks),
            "pending":tuple(k for k in identities if k not in completed),
            "uncertain_task":None,"error_type":None}
