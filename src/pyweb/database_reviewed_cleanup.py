"""Explicit cleanup plans for trusted SQLAlchemy models and predicates."""
from sqlalchemy import inspect,select,delete,and_,or_
from .orm_tools import savepoint,sync_call,predicate

def cleanup_key_columns(model):
    keys=tuple(inspect(model).primary_key)
    if not 1<=len(keys)<=8: raise ValueError("Unsupported primary key")
    return keys

def cleanup_selection(model,identities,*,maximum=100):
    keys=cleanup_key_columns(model)
    if type(maximum) is not int or not 1<=maximum<=500 or not isinstance(identities,(list,tuple)) or len(identities)>maximum:
        raise ValueError("Invalid cleanup selection")
    rows=[]
    for row in identities:
        if not isinstance(row,(list,tuple)) or len(row)!=len(keys) or any(v is None for v in row):
            raise ValueError("Invalid identity")
        rows.append(tuple(row))
    if len(set(rows))!=len(rows): raise ValueError("Duplicate identity")
    return tuple(rows)

def reviewed_cleanup_plan(session,model,scope,*,limit=100):
    if type(limit) is not int or not 1<=limit<=500: raise ValueError("Invalid cleanup limit")
    keys=cleanup_key_columns(model);scope=predicate(scope)
    rows=session.execute(select(*keys).where(scope).order_by(*keys).limit(limit+1)).all()
    return {"identities":tuple(tuple(r) for r in rows[:limit]),"truncated":len(rows)>limit}

def cleanup_identity_filter(model,identities):
    rows=cleanup_selection(model,identities,maximum=500)
    keys=cleanup_key_columns(model)
    if not rows: raise ValueError("Empty cleanup selection")
    return or_(*(and_(*(k==v for k,v in zip(keys,row))) for row in rows))

def cleanup_authorize_plan(model,identities,*,actor,authorize):
    rows=cleanup_selection(model,identities,maximum=500)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,model,row) is not True for row in rows):
        raise PermissionError("Cleanup denied")
    return rows

def cleanup_verify_plan(session,model,scope,identities,*,limit=100):
    expected=cleanup_selection(model,identities,maximum=limit)
    current=reviewed_cleanup_plan(session,model,scope,limit=limit)
    if current["identities"]!=expected: raise RuntimeError("Cleanup selection changed")
    return current

def cleanup_delete_reviewed(session,model,scope,identities,*,actor,authorize,confirmed=False):
    if confirmed is not True: raise PermissionError("Confirmation required")
    if not session.in_transaction(): raise RuntimeError("Transaction required")
    rows=cleanup_authorize_plan(model,identities,actor=actor,authorize=authorize)
    scope=predicate(scope)
    if not rows:return 0
    # This helper establishes a physical SQLite BEGIN before SAVEPOINT.
    with savepoint(session):
        count=session.execute(delete(model).where(scope,cleanup_identity_filter(model,rows))).rowcount
        if count!=len(rows): raise RuntimeError("Cleanup selection changed")
    return count

def cleanup_execute_reviewed(session,model,scope,identities,*,actor,authorize,confirmed=False,limit=100):
    if confirmed is not True: raise PermissionError("Confirmation required")
    if not session.in_transaction(): raise RuntimeError("Transaction required")
    rows=cleanup_authorize_plan(model,identities,actor=actor,authorize=authorize)
    with savepoint(session):
        cleanup_verify_plan(session,model,scope,rows,limit=limit)
        return cleanup_delete_reviewed(session,model,scope,rows,actor=actor,authorize=authorize,confirmed=True)

def cleanup_review_report(plan):
    if not isinstance(plan,dict) or set(plan)!={"identities","truncated"} or not isinstance(plan["identities"],tuple) or type(plan["truncated"]) is not bool:
        raise ValueError("Invalid cleanup plan")
    return {"selected":len(plan["identities"]),"truncated":plan["truncated"]}

def cleanup_plan_changes(model,before,after):
    a,b=(cleanup_selection(model,rows,maximum=500) for rows in (before,after))
    return {"added":tuple(r for r in b if r not in a),"removed":tuple(r for r in a if r not in b)}
