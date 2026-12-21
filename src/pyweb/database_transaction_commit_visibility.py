import operator

def verify_commit_visibility(db,write,read,*,expected,compare=operator.eq):
    if not all(callable(fn) for fn in (write,read,compare)):raise TypeError("Callbacks required")
    with db.transaction() as session:write(session)
    with db.transaction() as session:actual=read(session)
    matched=compare(actual,expected)
    if type(matched) is not bool:raise TypeError("Expected boolean comparison result")
    if not matched:raise AssertionError("Committed value not visible in a new session")
    return actual

def visibility_compare(actual,expected,compare=operator.eq):
    if not callable(compare):raise TypeError("Expected comparator")
    matched=compare(actual,expected)
    if type(matched) is not bool:raise TypeError("Expected boolean comparison")
    if not matched:raise AssertionError("Unexpected transaction visibility")
    return actual


def visibility_read(db,read):
    from .orm_tools import sync_call
    if not callable(read):raise TypeError("Expected reader")
    with db.transaction() as session:return sync_call(read,session)


def visibility_snapshot(db,readers):
    from .orm_tools import sync_call
    if not isinstance(readers,dict) or len(readers)>100 or any(not callable(fn) for fn in readers.values()):
        raise ValueError("Invalid readers")
    with db.transaction() as session:return {key:sync_call(fn,session) for key,fn in readers.items()}


def visibility_require_snapshot(db,readers,expected):
    if not isinstance(expected,dict) or set(readers)!=set(expected):raise ValueError("Snapshot keys mismatch")
    return visibility_compare(visibility_snapshot(db,readers),expected)


def visibility_commit(db,write,read,*,expected):
    from .orm_tools import sync_call
    if not all(callable(fn) for fn in (write,read)):raise TypeError("Callbacks required")
    with db.transaction() as session:sync_call(write,session)
    return visibility_compare(visibility_read(db,read),expected)


def visibility_rollback(db,write,read,*,expected):
    from .orm_tools import sync_call
    if not all(callable(fn) for fn in (write,read)):raise TypeError("Callbacks required")
    class RollbackProbe(Exception):pass
    try:
        with db.transaction() as session:
            sync_call(write,session)
            raise RollbackProbe()
    except RollbackProbe:pass
    else:raise RuntimeError("Rollback exception suppressed")
    return visibility_compare(visibility_read(db,read),expected)


def visibility_unchanged(db,write,read):
    baseline=visibility_read(db,read)
    return visibility_rollback(db,write,read,expected=baseline)


def visibility_commit_sequence(db,writes,read,*,expected):
    from itertools import islice
    from .orm_tools import sync_call
    rows=tuple(islice(writes,101))
    if len(rows)>100 or not callable(read) or any(not callable(fn) for fn in rows):raise ValueError("Invalid callbacks")
    with db.transaction() as session:
        for fn in rows:sync_call(fn,session)
    return visibility_compare(visibility_read(db,read),expected)


def visibility_transition(db,write,read):
    from .orm_tools import sync_call
    before=visibility_read(db,read)
    with db.transaction() as session:sync_call(write,session)
    return {"before":before,"after":visibility_read(db,read)}


def visibility_require_transition(db,write,read,*,before,after):
    visibility_compare(visibility_read(db,read),before)
    return visibility_commit(db,write,read,expected=after)
