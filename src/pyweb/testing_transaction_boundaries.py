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
        if not (before==after): raise AssertionError(f"Row count changed: {before} to {after}")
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

def assert_isolated_rollback(db,table,operation,*,limit=1000):
    return assert_unchanged_rows(db,table,lambda:run_isolated(db,operation),limit=limit)

def transaction_detail_report(session):
    return {"active":bool(session.in_transaction()),"nested":bool(session.in_nested_transaction()),"dirty":len(session.dirty),"new":len(session.new),"deleted":len(session.deleted)}


def session_pending_counts(session):
    return {k:len(getattr(session,k)) for k in ('new','dirty','deleted')}


def assert_clean_session(session):
    if any(session_pending_counts(session).values()):raise AssertionError('Pending changes')
    return True


def assert_usable_session(session):
    if not session.is_active:raise AssertionError('Inactive session')
    return session


def assert_root_transaction(session):
    if not session.in_transaction() or session.in_nested_transaction():raise AssertionError('Expected root transaction')
    return session


def session_snapshot_pair(session,statement,operation,**limits):
    if not callable(operation):raise TypeError('Operation required')
    before=capture_rows(session,statement,**limits);operation(session);after=capture_rows(session,statement,**limits)
    return {'before':before,'after':after}


def assert_session_snapshot_unchanged(session,statement,operation,**limits):
    result=session_snapshot_pair(session,statement,operation,**limits)
    return assert_snapshot_equal(result['before'],result['after'])


def assert_snapshot_delta(before,after,*,added=(),removed=()):
    from collections import Counter
    actual=snapshot_diff(before,after)
    if Counter(actual['added'])!=Counter(added) or Counter(actual['removed'])!=Counter(removed):raise AssertionError('Unexpected snapshot delta')
    return True


def assert_query_row_count(session,statement,expected,**limits):
    if type(expected) is not int or expected<0:raise ValueError('Invalid expected count')
    actual=len(capture_rows(session,statement,**limits))
    if actual!=expected:raise AssertionError('Unexpected query row count')
    return actual


def assert_query_empty(session,statement,**limits):
    return assert_query_row_count(session,statement,0,**limits)==0


def assert_query_single_row(session,statement,expected,**limits):
    rows=capture_rows(session,statement,**limits)
    if rows!=(tuple(expected),):raise AssertionError('Unexpected query row')
    return rows[0]

def snapshot_identity_index(rows,*,positions=(0,),maximum=1000):
    from itertools import islice
    if not isinstance(positions,(tuple,list)) or not positions or len(positions)>32 or any(type(p) is not int or p<0 for p in positions) or len(set(positions))!=len(positions) or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid snapshot policy')
    rows=tuple(islice(rows,maximum+1))
    if len(rows)>maximum: raise ValueError('Snapshot budget exceeded')
    result={}
    for row in rows:
        if not isinstance(row,(list,tuple)) or max(positions)>=len(row): raise ValueError('Invalid row')
        key=tuple(row[p] for p in positions)
        try:
            if key in result: raise ValueError('Duplicate identity')
            result[key]=tuple(row)
        except TypeError as exc: raise ValueError('Unhashable identity') from exc
    return result

def snapshot_identity_diff(before,after,**policy):
    a,b=(snapshot_identity_index(v,**policy) for v in (before,after))
    return {'added':tuple(k for k in b if k not in a),'removed':tuple(k for k in a if k not in b),'changed':tuple(k for k in a if k in b and a[k]!=b[k]),'unchanged':tuple(k for k in a if k in b and a[k]==b[k])}

def snapshot_require_identity_set(before,after,**policy):
    r=snapshot_identity_diff(before,after,**policy)
    if r['added'] or r['removed']: raise AssertionError('Identity set changed')
    return r

def snapshot_assert_no_removals(before,after,**policy):
    r=snapshot_identity_diff(before,after,**policy)
    if r['removed']: raise AssertionError('Snapshot rows removed')
    return r

def snapshot_assert_only_changes(before,after,allowed,**policy):
    if not isinstance(allowed,(tuple,list)) or len(allowed)>10000: raise ValueError('Invalid identities')
    r=snapshot_identity_diff(before,after,**policy)
    if not set((*r['added'],*r['removed'],*r['changed']))<=set(allowed): raise AssertionError('Unexpected identities changed')
    return r

def snapshot_change_counts(before,after,**policy):
    return {k:len(v) for k,v in snapshot_identity_diff(before,after,**policy).items()}

def snapshot_changed_rows(before,after,**policy):
    a,b=(snapshot_identity_index(v,**policy) for v in (before,after))
    return {k:{'before':a.get(k),'after':b.get(k)} for k in dict.fromkeys((*a,*b)) if a.get(k)!=b.get(k)}

def snapshot_require_unchanged_fields(before,after,*,fields,positions=(0,),maximum=1000):
    if not isinstance(fields,(list,tuple)) or not fields or any(type(p) is not int or p<0 for p in fields): raise ValueError('Invalid fields')
    a,b=(snapshot_identity_index(v,positions=positions,maximum=maximum) for v in (before,after))
    for key in a.keys()&b.keys():
        if max(fields)>=min(len(a[key]),len(b[key])) or any(a[key][p]!=b[key][p] for p in fields): raise AssertionError('Protected fields changed')
    return True

def snapshot_assert_identity_delta(before,after,*,added=(),removed=(),changed=(),**policy):
    row=snapshot_identity_diff(before,after,**policy)
    if any(set(row[k])!=set(v) for k,v in (('added',added),('removed',removed),('changed',changed))): raise AssertionError('Unexpected identity delta')
    return row

def assert_query_identity_delta(session,statement,operation,*,added=(),removed=(),changed=(),positions=(0,),max_rows=1000):
    r=session_snapshot_pair(session,statement,operation,max_rows=max_rows)
    return snapshot_assert_identity_delta(r['before'],r['after'],added=added,removed=removed,changed=changed,positions=positions,maximum=max_rows)
