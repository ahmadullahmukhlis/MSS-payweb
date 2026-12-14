from sqlalchemy.exc import IntegrityError
def attempt_insert(session,operation):
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    if session.new or session.dirty or session.deleted:raise RuntimeError("Flush pending changes before savepoint")
    try:
        with session.begin_nested():
            result=operation(session)
            session.flush()
        return True,result
    except IntegrityError:return False,None
