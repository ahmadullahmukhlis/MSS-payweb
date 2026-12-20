from contextlib import contextmanager

@contextmanager
def savepoint(session):
    """Isolate an operation in a nested SQLAlchemy transaction."""
    with session.begin_nested():
        yield session

def execute_isolated(session, operation, *args, **kwargs):
    if not callable(operation):
        raise TypeError("Expected callable operation")
    with savepoint(session):
        return operation(session,*args,**kwargs)
