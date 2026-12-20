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
