"""Explicit recoverable units of work inside an existing transaction."""
from sqlalchemy.exc import IntegrityError

def attempt(session,operation,*,recover=(IntegrityError,)):
    if not session.in_transaction():
        raise RuntimeError("An outer transaction is required")
    if not callable(operation) or not isinstance(recover,tuple) or not recover or any(not isinstance(t,type) or not issubclass(t,Exception) for t in recover):
        raise ValueError("Invalid savepoint operation")
    # Flush unrelated pending work outside the recovery boundary.
    session.flush()
    ensure_savepoint_parent(session)
    try:
        with session.begin_nested():
            from .orm_tools import sync_call
            result=sync_call(operation,session)
            session.flush()
        return True,result
    except recover:
        return False,None

def require_outer_transaction(session):
    if not session.in_transaction() or not session.is_active:
        raise RuntimeError("An active outer transaction is required")
    return session

def ensure_savepoint_parent(session):
    require_outer_transaction(session)
    connection=session.connection()
    if connection.dialect.name=="sqlite" and getattr(connection.connection.driver_connection,"in_transaction",None) is False:
        connection.exec_driver_sql("BEGIN")
    return session

def validate_recoverable_errors(recover):
    if not isinstance(recover,tuple) or not recover or len(recover)>32 or any(not isinstance(t,type) or not issubclass(t,Exception) for t in recover):
        raise ValueError("Invalid recovery policy")
    return recover

def attempt_value(session,operation,*,default=None,recover=(IntegrityError,)):
    success,value=attempt(session,operation,recover=validate_recoverable_errors(recover))
    return value if success else default

def attempt_required(session,operation,*,recover=(IntegrityError,)):
    success,value=attempt(session,operation,recover=validate_recoverable_errors(recover))
    if not success:
        raise RuntimeError("Recoverable operation failed")
    return value

def attempt_batch(session,operations,*,recover=(IntegrityError,),maximum=100):
    from itertools import islice
    validate_recoverable_errors(recover)
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid batch budget")
    rows=tuple(islice(operations,maximum+1))
    if len(rows)>maximum or any(not callable(v) for v in rows): raise ValueError("Invalid operations")
    require_outer_transaction(session)
    return tuple(attempt(session,op,recover=recover) for op in rows)

def attempt_batch_report(session,operations,**options):
    rows=attempt_batch(session,operations,**options)
    return {"succeeded":sum(ok for ok,v in rows),"failed":sum(not ok for ok,v in rows),"results":rows}

def attempt_first_success(session,operations,*,recover=(IntegrityError,),maximum=100):
    from itertools import islice
    validate_recoverable_errors(recover)
    if type(maximum) is not int or not 1<=maximum<=100: raise ValueError("Invalid batch budget")
    rows=tuple(islice(operations,maximum+1))
    if len(rows)>maximum or any(not callable(v) for v in rows): raise ValueError("Invalid operations")
    require_outer_transaction(session)
    for i,op in enumerate(rows):
        success,value=attempt(session,op,recover=recover)
        if success: return {"index":i,"value":value}
    return None

def attempt_atomic_batch(session,operations,*,recover=(IntegrityError,),maximum=100):
    from itertools import islice
    from .orm_tools import sync_call
    validate_recoverable_errors(recover)
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid batch budget")
    rows=tuple(islice(operations,maximum+1))
    if len(rows)>maximum or any(not callable(v) for v in rows): raise ValueError("Invalid operations")
    def operation(s):
        values=[]
        for op in rows:
            values.append(sync_call(op,s));s.flush()
        return tuple(values)
    return attempt(session,operation,recover=recover)

def attempt_with_observer(session,operation,observe,*,recover=(IntegrityError,)):
    from .orm_tools import sync_call
    if not callable(observe): raise TypeError("Observer required")
    success,value=attempt(session,operation,recover=validate_recoverable_errors(recover))
    sync_call(observe,success)
    return success,value
