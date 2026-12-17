from contextlib import contextmanager
from sqlalchemy.orm import Session

@contextmanager
def isolated_session(db):
    with db.engine.connect() as connection:
        outer=connection.begin()
        try:
            with Session(bind=connection,join_transaction_mode="create_savepoint",expire_on_commit=False) as session:
                yield session
        finally:
            if outer.is_active:outer.rollback()

def assert_no_changes(db,model,operation):
    from sqlalchemy import select,func
    with db.transaction() as s:before=s.scalar(select(func.count()).select_from(model))
    operation()
    with db.transaction() as s:after=s.scalar(select(func.count()).select_from(model))
    assert before==after,f"Row count changed: {before} to {after}"

def validate_snapshot_limit(limit):
    if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid snapshot limit")
    return limit

def row_snapshot(db,table,*,limit=1000):
    from sqlalchemy import select
    validate_snapshot_limit(limit)
    keys=tuple(table.primary_key.columns)
    if not keys:raise ValueError("Primary key required")
    with db.transaction() as s:rows=list(s.execute(select(table).order_by(*keys).limit(limit+1)))
    if len(rows)>limit:raise ValueError("Snapshot exceeds limit")
    return tuple(tuple(row) for row in rows)

def snapshot_diff(before,after):
    from collections import Counter
    a=Counter(before);b=Counter(after)
    return {"removed":tuple((a-b).elements()),"added":tuple((b-a).elements())}

def assert_snapshot_equal(before,after):
    if before!=after:raise AssertionError("Database snapshot changed")
    return True

def assert_unchanged_rows(db,table,operation,*,limit=1000):
    before=row_snapshot(db,table,limit=limit)
    try:return operation()
    finally:assert_snapshot_equal(before,row_snapshot(db,table,limit=limit))

def assert_active_transaction(session):
    if not session.in_transaction():raise AssertionError("No active transaction")
    return session

def assert_no_transaction(session):
    if session.in_transaction():raise AssertionError("Unexpected active transaction")
    return True

def run_isolated(db,operation):
    if not callable(operation):raise TypeError("Operation required")
    with isolated_session(db) as session:return operation(session)

def assert_isolated_rollback(db,table,operation,*,limit=1000):
    return assert_unchanged_rows(db,table,lambda:run_isolated(db,operation),limit=limit)

def transaction_report(session):
    return {"active":bool(session.in_transaction()),"nested":bool(session.in_nested_transaction()),"dirty":len(session.dirty),"new":len(session.new),"deleted":len(session.deleted)}
