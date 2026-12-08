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
