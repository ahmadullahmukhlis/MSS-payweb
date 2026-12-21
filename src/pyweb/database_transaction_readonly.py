from contextlib import contextmanager
from sqlalchemy import text

@contextmanager
def readonly_transaction(db):
    if db.engine.dialect.name!="postgresql":raise NotImplementedError("PostgreSQL required")
    with db.transaction() as session:
        session.execute(text("SET TRANSACTION READ ONLY"))
        yield session

def readonly_supported(db):
    return db.engine.dialect.name=="postgresql"

def readonly_status(session):
    if session.get_bind().dialect.name!="postgresql" or not session.in_transaction(): raise RuntimeError("Active PostgreSQL transaction required")
    return session.execute(text("SHOW transaction_read_only")).scalar_one()=="on"

def readonly_require(session):
    if not readonly_status(session): raise RuntimeError("Read-only transaction required")
    return session

def readonly_run(db,callback):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError("Expected callback")
    with readonly_transaction(db) as session: return sync_call(callback,readonly_require(session))

def readonly_select(statement):
    from sqlalchemy.sql import Select
    if not isinstance(statement,Select): raise TypeError("Expected SQLAlchemy SELECT")
    return statement

def readonly_rows(db,statement,parameters=None,*,limit=1000):
    statement=readonly_select(statement)
    if type(limit) is not int or not 1<=limit<=10000: raise ValueError("Invalid limit")
    clause=statement._limit_clause
    size=getattr(clause,"value",None)
    if clause is not None and (type(size) is not int or size<0): raise ValueError("Expected literal limit")
    bounded=statement.limit(min(size,limit+1) if clause is not None else limit+1)
    def work(session):
        rows=session.execute(bounded,parameters or {}).mappings().all()
        if len(rows)>limit: raise ValueError("Row limit exceeded")
        return [dict(row) for row in rows]
    return readonly_run(db,work)

def readonly_scalar(db,statement,parameters=None):
    rows=readonly_rows(db,statement,parameters,limit=1)
    if len(rows)!=1 or len(rows[0])!=1: raise ValueError("Expected one scalar")
    return next(iter(rows[0].values()))

def readonly_exists(db,statement,parameters=None):
    from sqlalchemy import select
    return bool(readonly_scalar(db,select(readonly_select(statement).exists()),parameters))

def readonly_dependency(db):
    def dependency():
        with readonly_transaction(db) as session: yield readonly_require(session)
    return dependency

def readonly_health(db):
    from sqlalchemy import select,literal
    if not readonly_supported(db): return {"supported":False,"ready":False}
    return {"supported":True,"ready":readonly_scalar(db,select(literal(1)))==1}
