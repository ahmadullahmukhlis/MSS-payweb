"""Explicit recoverable units of work inside an existing transaction."""
from sqlalchemy.exc import IntegrityError

def attempt(session,operation,*,recover=(IntegrityError,)):
    if not session.in_transaction():
        raise RuntimeError("An outer transaction is required")
    if not callable(operation) or not isinstance(recover,tuple) or not recover or any(not isinstance(t,type) or not issubclass(t,Exception) for t in recover):
        raise ValueError("Invalid savepoint operation")
    # Flush unrelated pending work outside the recovery boundary.
    session.flush()
    try:
        with session.begin_nested():
            result=operation(session)
            session.flush()
        return True,result
    except recover:
        return False,None

def require_outer_transaction(session):
    if not session.in_transaction(): raise RuntimeError('An outer transaction is required')
    return session

def savepoint_exceptions(recover):
    if not isinstance(recover,tuple) or not recover or any(not isinstance(t,type) or not issubclass(t,Exception) for t in recover): raise ValueError('Invalid recovery exceptions')
    return recover

def savepoint_call(session,operation,*,recover=(IntegrityError,)):
    from .orm_tools import sync_call
    require_outer_transaction(session); savepoint_exceptions(recover)
    if not callable(operation): raise TypeError('Expected operation')
    return attempt(session,lambda s:sync_call(operation,s),recover=recover)

def savepoint_require(session,operation):
    require_outer_transaction(session)
    from .orm_tools import sync_call
    session.flush()
    with session.begin_nested():
        value=sync_call(operation,session)
        session.flush()
        return value

def savepoint_plan(steps,*,limit=100):
    if type(limit) is not int or not 1<=limit<=500: raise ValueError('Invalid workflow budget')
    from itertools import islice
    steps=tuple(islice(steps,limit+1))
    if len(steps)>limit: raise ValueError('Workflow budget exceeded')
    names=set()
    for name,operation,deps in steps:
        if not isinstance(name,str) or not name or name in names or not callable(operation) or isinstance(deps,str) or not set(deps)<=names: raise ValueError('Invalid step or dependency')
        names.add(name)
    return steps

def savepoint_workflow(session,steps,*,recover=(IntegrityError,),limit=100):
    require_outer_transaction(session); savepoint_exceptions(recover)
    plan=savepoint_plan(steps,limit=limit); results={}
    for name,operation,deps in plan:
        if any(results[d]['status']!='ok' for d in deps):
            results[name]={'status':'skipped','value':None}; continue
        ok,value=savepoint_call(session,operation,recover=recover)
        results[name]={'status':'ok' if ok else 'failed','value':value}
    return results

def savepoint_atomic_group(session,operations,*,limit=100):
    from itertools import islice
    from .orm_tools import sync_call
    if type(limit) is not int or not 1<=limit<=500: raise ValueError('Invalid limit')
    ops=list(islice(operations,limit+1))
    if len(ops)>limit or not all(callable(op) for op in ops): raise ValueError('Invalid operations')
    return savepoint_call(session,lambda s:[sync_call(op,s) for op in ops])

def savepoint_success_values(results):
    return {name:r['value'] for name,r in results.items() if r['status']=='ok'}

def savepoint_failure_names(results):
    return tuple(name for name,r in results.items() if r['status']=='failed')

def savepoint_require_success(results):
    if any(r['status']!='ok' for r in results.values()): raise RuntimeError('Workflow did not complete')
    return savepoint_success_values(results)
