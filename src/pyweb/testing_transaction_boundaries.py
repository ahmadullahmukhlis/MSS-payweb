from contextlib import contextmanager
from sqlalchemy.orm import Session

@contextmanager
def isolated_session(db):
    with db.engine.connect() as connection:
        outer=connection.begin()
        try:
            # SQLite legacy transaction control does not emit BEGIN before SAVEPOINT.
            if connection.dialect.name=="sqlite":
                driver=connection.connection.driver_connection
                if not driver.in_transaction:connection.exec_driver_sql("BEGIN")
            with Session(bind=connection,join_transaction_mode="create_savepoint",expire_on_commit=False) as session:
                yield session
        finally:
            if outer.is_active:outer.rollback()

def assert_no_changes(db,model,operation,*,check_on_error=False):
    from sqlalchemy import select,func
    if not callable(operation) or type(check_on_error) is not bool:raise ValueError("Invalid operation policy")
    def count():
        with db.transaction() as s:return s.scalar(select(func.count()).select_from(model))
    before=count()
    def verify():
        after=count()
        assert before==after,f"Row count changed: {before} to {after}"
    try:operation()
    except Exception:
        if check_on_error:verify()
        raise
    else:verify()

def require_transaction(session,*,nested=False):
    if type(nested) is not bool or not session.in_transaction() or (nested and not session.in_nested_transaction()):raise AssertionError("Expected active transaction")
    return session

def require_closed_transaction(session):
    if session.in_transaction():raise AssertionError("Transaction still active")
    return True

def capture_rows(session,statement,*,max_rows=1000):
    if type(max_rows) is not int or not 1<=max_rows<=10000:raise ValueError("Invalid row limit")
    result=session.execute(statement)
    try:rows=tuple(tuple(r) for r in result.fetchmany(max_rows+1))
    finally:result.close()
    if len(rows)>max_rows:raise ValueError("Snapshot exceeds budget")
    return rows

def snapshot_query(db,statement,**limits):
    with db.transaction() as s:return capture_rows(s,statement,**limits)

def assert_snapshot_unchanged(db,statement,operation,**limits):
    if not callable(operation):raise TypeError("Operation required")
    before=snapshot_query(db,statement,**limits);operation();after=snapshot_query(db,statement,**limits)
    if before!=after:raise AssertionError("Query snapshot changed")
    return True

def run_isolated(db,operation):
    if not callable(operation):raise TypeError("Operation required")
    with isolated_session(db) as session:return operation(session)

@contextmanager
def rollback_scope(session):
    require_transaction(session)
    nested=session.begin_nested()
    try:yield session
    finally:
        if nested.is_active:nested.rollback()

def assert_savepoint_rollback(session,statement,operation,**limits):
    if not callable(operation):raise TypeError("Operation required")
    before=capture_rows(session,statement,**limits)
    with rollback_scope(session):operation(session)
    if before!=capture_rows(session,statement,**limits):raise AssertionError("Savepoint did not restore snapshot")
    return True

def snapshot_difference(before,after):
    from collections import Counter
    a,b=Counter(before),Counter(after)
    return {"added":tuple((b-a).elements()),"removed":tuple((a-b).elements())}

def transaction_report(session):
    return {"active":bool(session.in_transaction()),"nested":bool(session.in_nested_transaction()),"usable":bool(session.is_active)}
