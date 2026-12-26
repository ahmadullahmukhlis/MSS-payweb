from contextlib import contextmanager
from .orm_tools import savepoint

def pending_changes(session,*,net_only=False):
    if type(net_only) is not bool:raise ValueError("Invalid cleanliness policy")
    dirty=sum(1 for row in session.dirty if not net_only or session.is_modified(row,include_collections=True))
    return {"new":len(session.new),"dirty":dirty,"deleted":len(session.deleted)}

@contextmanager
def clean_session(db,*,net_only=False):
    if type(net_only) is not bool:raise ValueError("Invalid cleanliness policy")
    with db.transaction() as session:
        yield session
        if any(pending_changes(session,net_only=net_only).values()):raise RuntimeError("Unflushed ORM changes")


def is_clean(session,*,net_only=False):
    return not any(pending_changes(session,net_only=net_only).values())


def require_clean(session,*,net_only=False):
    if not is_clean(session,net_only=net_only): raise RuntimeError('Unflushed ORM changes')
    return session


def flush_clean(session,*,net_only=False):
    session.flush()
    return require_clean(session,net_only=net_only)


def pending_total(session,*,net_only=False):
    return sum(pending_changes(session,net_only=net_only).values())


def change_budget(session,*,maximum=1000,net_only=False):
    if type(maximum) is not int or maximum<0: raise ValueError('Invalid change budget')
    result=pending_changes(session,net_only=net_only)
    if sum(result.values())>maximum: raise RuntimeError('Pending change budget exceeded')
    return result


def pending_types(session,*,net_only=False):
    from collections import Counter
    if type(net_only) is not bool: raise ValueError('Invalid policy')
    return {'new':dict(Counter(type(r).__name__ for r in session.new)),'dirty':dict(Counter(type(r).__name__ for r in session.dirty if not net_only or session.is_modified(r,include_collections=True))),'deleted':dict(Counter(type(r).__name__ for r in session.deleted))}


def clean_savepoint(session,*,net_only=False):
    @contextmanager
    def scope():
        require_clean(session,net_only=net_only)
        with savepoint(session):
            yield session
            require_clean(session,net_only=net_only)
    return scope()


def clean_transaction(db,callback,*,net_only=False):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError('Expected callback')
    with clean_session(db,net_only=net_only) as session: return sync_call(callback,session)


def flush_transaction(db,callback,*,net_only=False):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError('Expected callback')
    with db.transaction() as session:
        result=sync_call(callback,session);flush_clean(session,net_only=net_only);return result


def cleanliness_report(session,*,net_only=False):
    rows=pending_changes(session,net_only=net_only)
    return {'clean':not any(rows.values()),'pending':rows,'total':sum(rows.values()),'types':pending_types(session,net_only=net_only)}

def pending_new(session):
    return pending_changes(session)['new']

def pending_dirty(session,*,net_only=False):
    return pending_changes(session,net_only=net_only)['dirty']

def pending_deleted(session):
    return pending_changes(session)['deleted']

def pending_category_budget(session,limits,*,net_only=False):
    if not isinstance(limits,dict) or not limits.keys()<={'new','dirty','deleted'} or any(type(v) is not int or v<0 for v in limits.values()): raise ValueError('Invalid budgets')
    counts=pending_changes(session,net_only=net_only)
    if any(counts[k]>v for k,v in limits.items()): raise RuntimeError('Change budget exceeded')
    return counts

def pending_category_report(session,limits,*,net_only=False):
    if not isinstance(limits,dict) or not limits.keys()<={'new','dirty','deleted'} or any(type(v) is not int or v<0 for v in limits.values()): raise ValueError('Invalid budgets')
    counts=pending_changes(session,net_only=net_only)
    return {'counts':counts,'overruns':{k:max(0,counts[k]-v) for k,v in limits.items()},'allowed':all(counts[k]<=v for k,v in limits.items())}

def require_no_deletes(session):
    return pending_category_budget(session,{'deleted':0})

def require_readonly_pending(session,*,net_only=True):
    return pending_category_budget(session,{'new':0,'dirty':0,'deleted':0},net_only=net_only)

def pending_model_counts(session,model,*,net_only=False):
    if not isinstance(model,type) or type(net_only) is not bool: raise ValueError('Invalid model policy')
    return {'new':sum(isinstance(x,model) for x in session.new),'dirty':sum(isinstance(x,model) and (not net_only or session.is_modified(x,include_collections=True)) for x in session.dirty),'deleted':sum(isinstance(x,model) for x in session.deleted)}

def require_pending_models(session,models,*,net_only=False):
    if not isinstance(models,(tuple,list)) or len(models)>100 or any(not isinstance(v,type) for v in models) or type(net_only) is not bool: raise ValueError('Invalid models')
    rows=(*session.new,*(x for x in session.dirty if not net_only or session.is_modified(x,include_collections=True)),*session.deleted)
    if any(not isinstance(v,tuple(models)) for v in rows): raise RuntimeError('Unexpected pending model')
    return session

def flush_with_budget(session,limits,*,net_only=False):
    report=pending_category_budget(session,limits,net_only=net_only)
    flush_clean(session,net_only=net_only)
    return report

def pending_model_inventory(session,models,*,net_only=False):
    if not isinstance(models,(tuple,list)) or not 1<=len(models)<=100 or any(not isinstance(v,type) for v in models) or len(set(models))!=len(models): raise ValueError('Invalid models')
    return {model:pending_model_counts(session,model,net_only=net_only) for model in models}

def pending_model_budget(session,limits,*,net_only=False):
    if not isinstance(limits,dict) or not limits or len(limits)>100: raise ValueError('Invalid budgets')
    rows=pending_model_inventory(session,list(limits),net_only=net_only)
    for model,policy in limits.items():
        if not isinstance(policy,dict) or not policy.keys()<={'new','dirty','deleted'} or any(type(v) is not int or v<0 for v in policy.values()): raise ValueError('Invalid budget')
        if any(rows[model][k]>v for k,v in policy.items()): raise RuntimeError('Model budget exceeded')
    return rows

def require_model_write_policy(session,limits,*,net_only=False):
    rows=pending_model_budget(session,limits,net_only=net_only)
    require_pending_models(session,list(limits),net_only=net_only)
    return rows

def pending_model_overruns(session,limits,*,net_only=False):
    rows=pending_model_inventory(session,list(limits),net_only=net_only);result={}
    for model,policy in limits.items():
        if not isinstance(policy,dict) or not policy.keys()<={'new','dirty','deleted'} or any(type(v) is not int or v<0 for v in policy.values()): raise ValueError('Invalid budget')
        result[model]={k:max(0,rows[model][k]-v) for k,v in policy.items()}
    return result

def pending_unapproved_models(session,models,*,net_only=False):
    pending_model_inventory(session,models,net_only=net_only)
    rows=(*session.new,*(r for r in session.dirty if not net_only or session.is_modified(r,include_collections=True)),*session.deleted)
    return tuple(dict.fromkeys(type(v) for v in rows if not isinstance(v,tuple(models))))

def pending_model_policy_report(session,limits,*,net_only=False):
    rows=pending_model_overruns(session,limits,net_only=net_only);unapproved=pending_unapproved_models(session,list(limits),net_only=net_only)
    return {'overruns':rows,'unapproved':unapproved,'allowed':not unapproved and not any(any(v.values()) for v in rows.values())}

def flush_model_policy(session,limits,*,net_only=False):
    rows=require_model_write_policy(session,limits,net_only=net_only);flush_clean(session,net_only=net_only)
    return rows

def model_policy_savepoint(session,limits,*,net_only=False):
    @contextmanager
    def scope():
        require_clean(session,net_only=net_only)
        with savepoint(session):
            yield session
            flush_model_policy(session,limits,net_only=net_only)
    return scope()

def model_policy_transaction(db,callback,limits,*,net_only=False):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError('Expected callback')
    with db.transaction() as session:
        result=sync_call(callback,session);flush_model_policy(session,limits,net_only=net_only);return result

def pending_model_require_empty(session,model,*,net_only=False):
    rows=pending_model_counts(session,model,net_only=net_only)
    if any(rows.values()): raise RuntimeError('Unexpected model changes')
    return session
