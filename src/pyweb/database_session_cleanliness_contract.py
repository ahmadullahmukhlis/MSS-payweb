from contextlib import contextmanager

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
        with session.begin_nested():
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
