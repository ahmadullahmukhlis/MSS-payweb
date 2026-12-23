from sqlalchemy.exc import IntegrityError

def attempt_insert(session,operation,*,recover=None):
    if not callable(operation) or (recover is not None and not callable(recover)):raise TypeError("Expected callable operation or recovery predicate")
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    if session.new or session.dirty or session.deleted:raise RuntimeError("Flush pending changes before savepoint")
    connection=session.connection()
    if connection.dialect.name=="sqlite":
        driver=connection.connection.driver_connection
        if not driver.in_transaction:connection.exec_driver_sql("BEGIN")
    try:
        with session.begin_nested():
            result=operation(session)
            session.flush()
        return True,result
    except IntegrityError as exc:
        if recover is not None:
            decision=recover(exc)
            if type(decision) is not bool:raise TypeError("Recovery predicate must return bool")
            if not decision:raise
        return False,None

def integrity_code(error):
    orig=getattr(error,"orig",error)
    return getattr(orig,"sqlstate",None) or getattr(orig,"pgcode",None) or getattr(orig,"sqlite_errorname",None)

def is_unique_violation(error):
    return integrity_code(error) in ("23505","SQLITE_CONSTRAINT_UNIQUE","SQLITE_CONSTRAINT_PRIMARYKEY")

def is_foreign_key_violation(error):
    return integrity_code(error) in ("23503","SQLITE_CONSTRAINT_FOREIGNKEY")

def is_notnull_violation(error):
    return integrity_code(error) in ("23502","SQLITE_CONSTRAINT_NOTNULL")

def is_check_violation(error):
    return integrity_code(error) in ("23514","SQLITE_CONSTRAINT_CHECK")

def attempt_unique_insert(session,operation):
    return attempt_insert(session,operation,recover=is_unique_violation)

def attempt_insert_batch(session,operations,*,maximum=100,recover=None):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid operation budget")
    rows=tuple(islice(operations,maximum+1))
    if len(rows)>maximum or any(not callable(v) for v in rows): raise ValueError("Invalid operations")
    return tuple(attempt_insert(session,v,recover=recover) for v in rows)

def attempt_insert_report(session,operations,**policy):
    rows=attempt_insert_batch(session,operations,**policy)
    return {"inserted":sum(ok for ok,_ in rows),"rejected":sum(not ok for ok,_ in rows),"results":rows}

def insert_or_existing(session,operation,lookup):
    from .orm_tools import sync_call
    if not callable(lookup): raise TypeError("Expected lookup")
    ok,value=attempt_unique_insert(session,operation)
    return {"created":ok,"value":value if ok else sync_call(lookup,session)}

def attempt_insert_values(session,values,operation,*,maximum=100,recover=None):
    from itertools import islice
    if not callable(operation) or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid policy")
    rows=tuple(islice(values,maximum+1))
    if len(rows)>maximum: raise ValueError("Value budget exceeded")
    return attempt_insert_batch(session,[lambda s,v=v:operation(s,v) for v in rows],maximum=maximum,recover=recover)

def integrity_kind(error):
    if not isinstance(error,IntegrityError):raise TypeError('Expected integrity error')
    for name,predicate in [('unique',is_unique_violation),('foreign-key',is_foreign_key_violation),('not-null',is_notnull_violation),('check',is_check_violation)]:
        if predicate(error):return name
    return 'unknown'

def recovery_policy(kinds):
    if not isinstance(kinds,(tuple,list,set,frozenset)) or not kinds or any(k not in ('unique','foreign-key','not-null','check') for k in kinds):raise ValueError('Invalid recovery policy')
    return frozenset(kinds)

def recover_only(kinds):
    allowed=recovery_policy(kinds)
    return lambda error:integrity_kind(error) in allowed

def attempt_with_policy(session,operation,*,kinds=('unique',)):
    from .orm_tools import sync_call
    if not callable(operation):raise TypeError('Operation required')
    return attempt_insert(session,lambda s:sync_call(operation,s),recover=recover_only(kinds))

def named_insert_operations(operations,*,maximum=100):
    from collections.abc import Mapping
    if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(operations,Mapping) or not 1<=len(operations)<=maximum or any(not isinstance(k,str) or not k or not callable(v) for k,v in operations.items()):raise ValueError('Invalid operation registry')
    return tuple(operations.items())

def attempt_named_inserts(session,operations,*,maximum=100,kinds=('unique',)):
    from .orm_tools import sync_call
    rows=named_insert_operations(operations,maximum=maximum);allowed=recovery_policy(kinds);results={}
    for name,operation in rows:
        rejected=[]
        def recover(error):
            kind=integrity_kind(error);rejected.append(kind);return kind in allowed
        ok,value=attempt_insert(session,lambda s:sync_call(operation,s),recover=recover)
        results[name]={'inserted':ok,'value':value,'constraint':None if ok else rejected[0]}
    return results

def named_insert_summary(results):
    if not isinstance(results,dict) or len(results)>1000 or any(not isinstance(v,dict) or type(v.get('inserted')) is not bool for v in results.values()):raise ValueError('Invalid results')
    return {'inserted':tuple(k for k,v in results.items() if v['inserted']),'rejected':tuple(k for k,v in results.items() if not v['inserted'])}

def require_all_inserts(results):
    if named_insert_summary(results)['rejected']:raise RuntimeError('One or more inserts rejected')
    return {k:v['value'] for k,v in results.items()}

def attempt_insert_transaction(db,operations,*,maximum=100,kinds=('unique',),require_all=False):
    if type(require_all) is not bool:raise ValueError('Invalid transaction policy')
    rows=dict(named_insert_operations(operations,maximum=maximum));recovery_policy(kinds)
    with db.transaction() as session:
        results=attempt_named_inserts(session,rows,maximum=maximum,kinds=kinds)
        if require_all:require_all_inserts(results)
        return results

def insert_rejected_operations(operations,results):
    rows=dict(named_insert_operations(operations));report=named_insert_summary(results)
    if rows.keys()!=results.keys():raise ValueError('Operation inventory mismatch')
    return {name:rows[name] for name in report['rejected']}
