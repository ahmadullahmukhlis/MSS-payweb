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
