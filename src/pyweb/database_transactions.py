from contextlib import contextmanager
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from .orm_tools import savepoint
def transaction(db):return db.transaction()
def nested(session):return savepoint(session)
def flush(session):session.flush()
def rollback(session):session.rollback()
def is_active(session):return session.is_active
def in_transaction(session):return session.in_transaction()
def connection_dialect(session):return session.get_bind().dialect.name
def isolation_level(session):return session.connection().get_isolation_level()
def execute_scalar(session,statement,parameters=None):return session.execute(statement,parameters or {}).scalar_one()
def execute_rows(session,statement,parameters=None):return [dict(row) for row in session.execute(statement,parameters or {}).mappings()]
def serialization_failure(error):
    orig=getattr(error,"orig",error)
    return getattr(orig,"sqlstate",getattr(orig,"pgcode",None)) in ("40001","40P01")
def retry_transaction(db,callback,attempts=3):
    if type(attempts) is not int or not 1<=attempts<=5:raise ValueError("Invalid attempts")
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError("Expected transaction callback")
    for attempt in range(attempts):
        try:
            with db.transaction() as session:return sync_call(callback,session)
        except DBAPIError as error:
            if error.connection_invalidated or attempt+1==attempts or not serialization_failure(error):raise

def execute_scalar_or_none(session,statement,parameters=None):
    return session.execute(statement,parameters or {}).scalar_one_or_none()

def execute_first(session,statement,parameters=None):
    row=session.execute(statement,parameters or {}).mappings().first()
    return None if row is None else dict(row)

def execute_exists(session,statement,parameters=None):
    return session.execute(statement,parameters or {}).first() is not None

def execute_count(session,statement,parameters=None):
    from sqlalchemy import select,func
    return session.execute(select(func.count()).select_from(statement.subquery()),parameters or {}).scalar_one()

def execute_bounded_rows(session,statement,limit,parameters=None):
    if type(limit) is not int or not 1<=limit<=10000: raise ValueError('Invalid limit')
    result=session.execute(statement,parameters or {}).mappings()
    try: return [dict(row) for row in result.fetchmany(limit)]
    finally: result.close()

def execute_row_batches(session,statement,batch_size=100,parameters=None):
    if type(batch_size) is not int or not 1<=batch_size<=10000: raise ValueError('Invalid batch size')
    result=session.execute(statement,parameters or {}).mappings()
    try:
        for batch in result.partitions(batch_size): yield [dict(row) for row in batch]
    finally: result.close()

def run_transaction(db,callback):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError("Expected transaction callback")
    with db.transaction() as session:return sync_call(callback,session)

def run_nested(session,callback):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError("Expected transaction callback")
    with savepoint(session):return sync_call(callback,session)

def require_transaction(session):
    if not session.in_transaction() or not session.is_active: raise RuntimeError('Active transaction required')
    return session

def execute_scalar_list(session,statement,parameters=None):
    return list(session.execute(statement,parameters or {}).scalars())

def execute_one_row(session,statement,parameters=None):
    result=session.execute(statement,parameters or {}).mappings()
    try:
        return dict(result.one())
    finally:
        result.close()

def execute_optional_row(session,statement,parameters=None):
    result=session.execute(statement,parameters or {}).mappings()
    try:
        row=result.one_or_none()
        return None if row is None else dict(row)
    finally:
        result.close()

def execute_unique_rows(session,statement,parameters=None):
    result=session.execute(statement,parameters or {}).mappings().unique()
    try:
        return [dict(row) for row in result]
    finally:
        result.close()

def execute_exact_rows(session,statement,count,parameters=None):
    if type(count) is not int or not 0<=count<=10000:
        raise ValueError("Invalid expected row count")
    result=session.execute(statement,parameters or {}).mappings()
    try:
        rows=result.fetchmany(count+1)
        if len(rows)!=count:
            raise ValueError("Unexpected row count")
        return [dict(row) for row in rows]
    finally:
        result.close()

def execute_limited_scalars(session,statement,maximum,parameters=None):
    if type(maximum) is not int or not 0<=maximum<=10000:
        raise ValueError("Invalid result budget")
    result=session.execute(statement,parameters or {}).scalars()
    try:
        rows=result.fetchmany(maximum+1)
        if len(rows)>maximum:
            raise ValueError("Scalar budget exceeded")
        return list(rows)
    finally:
        result.close()

def execute_keyed_rows(session,statement,key,*,maximum=1000,parameters=None):
    if not isinstance(key,str) or not key or type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid key projection")
    result=session.execute(statement,parameters or {}).mappings()
    try:
        rows=result.fetchmany(maximum+1)
        if len(rows)>maximum:
            raise ValueError("Row budget exceeded")
        keyed={}
        for row in rows:
            identity=row[key]
            if identity is None or identity in keyed:
                raise ValueError("Missing or duplicate identity")
            keyed[identity]=dict(row)
        return keyed
    finally:
        result.close()

def execute_affected_rows(session,statement,parameters=None,*,expected=None):
    if expected is not None and (type(expected) is not int or expected<0):
        raise ValueError("Invalid expected count")
    require_transaction(session)
    # A savepoint guarantees cardinality rejection does not leave the write applied.
    with session.begin_nested():
        result=session.execute(statement,parameters or {})
        try:
            count=result.rowcount
            if count<0 or (expected is not None and count!=expected):
                raise ValueError("Unexpected affected row count")
            return count
        finally:
            result.close()

def transaction_state(session):
    return {"active":bool(session.is_active),"transaction":bool(session.in_transaction()),"nested":bool(session.in_nested_transaction())}

def require_nested_transaction(session):
    require_transaction(session)
    if not session.in_nested_transaction():
        raise RuntimeError("Nested transaction required")
    return session

def run_transaction_steps(db,callbacks,*,maximum=100):
    from itertools import islice
    from .orm_tools import sync_call
    if type(maximum) is not int or not 1<=maximum<=1000:
        raise ValueError("Invalid step budget")
    steps=tuple(islice(callbacks,maximum+1))
    if len(steps)>maximum or any(not callable(step) for step in steps):
        raise ValueError("Invalid transaction steps")
    with db.transaction() as session:
        return tuple(sync_call(step,session) for step in steps)

def execute_column(session,statement,key,*,maximum=1000,parameters=None):
    rows=execute_maximum_rows(session,statement,maximum=maximum,parameters=parameters)
    return [r[key] for r in rows]

def execute_maximum_rows(session,statement,*,maximum=1000,parameters=None):
    if type(maximum) is not int or not 0<=maximum<=10000: raise ValueError("Invalid row budget")
    result=session.execute(statement,parameters or {}).mappings()
    try:
        rows=result.fetchmany(maximum+1)
        if len(rows)>maximum: raise ValueError("Row budget exceeded")
        return [dict(row) for row in rows]
    finally: result.close()

def execute_pairs(session,statement,key,value,*,maximum=1000,parameters=None):
    rows=execute_keyed_rows(session,statement,key,maximum=maximum,parameters=parameters)
    return {k:r[value] for k,r in rows.items()}

def execute_grouped_rows(session,statement,key,*,maximum=1000,parameters=None):
    rows=execute_maximum_rows(session,statement,maximum=maximum,parameters=parameters)
    result={}
    for row in rows: result.setdefault(row[key],[]).append(row)
    return result

def execute_required_columns(session,statement,columns,*,maximum=1000,parameters=None):
    if not isinstance(columns,(tuple,list)) or not columns or any(not isinstance(k,str) or not k for k in columns) or len(set(columns))!=len(columns): raise ValueError("Invalid projection")
    if type(maximum) is not int or not 0<=maximum<=10000: raise ValueError("Invalid row budget")
    result=session.execute(statement,parameters or {}).mappings()
    try:
        if not set(columns)<=set(result.keys()): raise ValueError("Required columns missing")
        rows=result.fetchmany(maximum+1)
        if len(rows)>maximum: raise ValueError("Row budget exceeded")
        return [{k:r[k] for k in columns} for r in rows]
    finally: result.close()

def execute_scalar_default(session,statement,default,parameters=None):
    result=session.execute(statement,parameters or {})
    try:
        row=result.one_or_none()
        return default if row is None else row[0]
    finally: result.close()

def execute_nonempty_rows(session,statement,*,maximum=1000,parameters=None):
    rows=execute_maximum_rows(session,statement,maximum=maximum,parameters=parameters)
    if not rows: raise LookupError("Expected rows")
    return rows

def execute_row_report(session,statement,*,maximum=1000,parameters=None):
    rows=execute_maximum_rows(session,statement,maximum=maximum,parameters=parameters)
    return {"count":len(rows),"empty":not rows,"rows":rows}

def execute_all_exist(session,statements,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid budget")
    rows=tuple(islice(statements,maximum+1))
    if len(rows)>maximum: raise ValueError("Statement budget exceeded")
    for statement,parameters in rows:
        result=session.execute(statement,parameters or {})
        try:
            if result.first() is None: return False
        finally: result.close()
    return True

def execute_savepoint_steps(session,callbacks,*,maximum=100):
    from itertools import islice
    from .orm_tools import sync_call
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid step budget")
    steps=tuple(islice(callbacks,maximum+1))
    if len(steps)>maximum or any(not callable(s) for s in steps): raise ValueError("Invalid steps")
    require_transaction(session)
    with session.begin_nested(): return tuple(sync_call(step,session) for step in steps)