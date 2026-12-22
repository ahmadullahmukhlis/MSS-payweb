from fastapi import HTTPException
MAX_REVISION=2**63-1
def require_revision(expected,actual):
    if type(expected) is not int or type(actual) is not int or not 0<=expected<MAX_REVISION or not 0<=actual<MAX_REVISION: raise HTTPException(422,"Invalid revision")
    if expected!=actual: raise HTTPException(409,"Component state changed")
    return actual+1
def revisioned_action(load_revision,apply):
    if not callable(load_revision) or not callable(apply): raise TypeError("Revision callbacks required")
    def handler(user,data):
        expected=getattr(data,"revision",None)
        if type(expected) is not int or not 0<=expected<MAX_REVISION: raise HTTPException(422,"Invalid revision")
        revision=load_revision(user,data)
        next_revision=require_revision(expected,revision)
        if apply(user,data,revision,next_revision) is not True: raise HTTPException(409,"Component state changed")
    return handler

def revision_inventory(revisions):
    if not isinstance(revisions,dict) or not 1<=len(revisions)<=1000 or any(not isinstance(k,str) or not k or type(v) is not int or not 0<=v<MAX_REVISION for k,v in revisions.items()):raise ValueError('Invalid revision inventory')
    return dict(revisions)

def revision_batch_plan(expected,actual):
    a,b=map(revision_inventory,(expected,actual))
    if a.keys()!=b.keys():raise HTTPException(409,'Component inventory changed')
    return {k:require_revision(v,b[k]) for k,v in a.items()}

def revision_conflicts(expected,actual):
    a,b=map(revision_inventory,(expected,actual))
    return {'missing':tuple(sorted(a.keys()-b.keys())),'added':tuple(sorted(b.keys()-a.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def revision_batch_report(expected,actual):
    report=revision_conflicts(expected,actual)
    return {**report,'ready':not any(report.values())}

def revision_action_data(data):
    expected=getattr(data,'revision',None)
    if type(expected) is not int or not 0<=expected<MAX_REVISION:raise HTTPException(422,'Invalid revision')
    return expected

def revision_authorized_action(load_revision,apply,authorize):
    from .orm_tools import sync_call
    if not all(callable(v) for v in (load_revision,apply,authorize)):raise TypeError('Expected callbacks')
    def handler(user,data):
        expected=revision_action_data(data)
        if user is None or sync_call(authorize,user,data) is not True:raise HTTPException(403,'Action denied')
        actual=sync_call(load_revision,user,data);next_revision=require_revision(expected,actual)
        if sync_call(apply,user,data,actual,next_revision) is not True:raise HTTPException(409,'Component state changed')
        return next_revision
    return handler

def revision_batch_action(load,apply,authorize):
    from .orm_tools import sync_call
    if not all(callable(v) for v in (load,apply,authorize)):raise TypeError('Expected callbacks')
    def handler(user,expected):
        revisions=revision_inventory(expected)
        if user is None or any(sync_call(authorize,user,k) is not True for k in revisions):raise HTTPException(403,'Action denied')
        actual=sync_call(load,user,tuple(revisions));plan=revision_batch_plan(revisions,actual)
        if sync_call(apply,user,revisions,plan) is not True:raise HTTPException(409,'Component state changed')
        return plan
    return handler

def revision_digest(revisions):
    import hashlib,json
    return hashlib.sha256(json.dumps(revision_inventory(revisions),sort_keys=True).encode()).hexdigest()

def revision_checkpoint(revisions):
    values=revision_inventory(revisions)
    return {'revisions':values,'digest':revision_digest(values)}

def revision_checkpoint_restore(document):
    import hmac
    if not isinstance(document,dict) or set(document)!={'revisions','digest'} or not isinstance(document['digest'],str) or not hmac.compare_digest(revision_digest(document['revisions']),document['digest']):raise ValueError('Checkpoint mismatch')
    return revision_inventory(document['revisions'])
