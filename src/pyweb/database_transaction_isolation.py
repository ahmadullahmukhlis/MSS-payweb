from contextlib import contextmanager
from sqlalchemy.orm import Session

@contextmanager
def isolated_transaction(db,level):
    if level not in {"READ COMMITTED","REPEATABLE READ","SERIALIZABLE","READ UNCOMMITTED"}:raise ValueError("Unsupported isolation level")
    with db.engine.connect().execution_options(isolation_level=level) as connection:
        with Session(bind=connection,expire_on_commit=False) as session:
            with session.begin():yield session

def isolation_levels(dialect):
    full=("READ COMMITTED","REPEATABLE READ","SERIALIZABLE","READ UNCOMMITTED")
    if dialect in ("postgresql","mysql","mariadb"): return full
    if dialect=="sqlite": return ("SERIALIZABLE","READ UNCOMMITTED")
    raise ValueError("Unsupported dialect")

def normalize_isolation(level):
    if not isinstance(level,str) or len(level)>64: raise ValueError("Invalid isolation level")
    value=" ".join(level.upper().replace("_"," ").split())
    if value not in isolation_levels("postgresql"): raise ValueError("Invalid isolation level")
    return value

def isolation_supported(dialect,level):
    return normalize_isolation(level) in isolation_levels(dialect)

def isolation_require(db,level):
    value=normalize_isolation(level)
    if not isolation_supported(db.engine.dialect.name,value): raise ValueError("Unsupported isolation")
    return value

def isolation_effective(session):
    if not session.in_transaction(): raise RuntimeError("Transaction required")
    return normalize_isolation(session.connection().get_isolation_level())

def isolation_default(db):
    with db.engine.connect() as connection: return normalize_isolation(connection.default_isolation_level)

def isolation_run(db,level,callback):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError("Expected callback")
    with isolated_transaction(db,isolation_require(db,level)) as session: return sync_call(callback,session)

def isolation_dependency(db,level):
    value=isolation_require(db,level)
    def dependency():
        with isolated_transaction(db,value) as session: yield session
    return dependency

def isolation_report(db,level):
    value=normalize_isolation(level)
    return {"dialect":db.engine.dialect.name,"requested":value,"default":isolation_default(db),"supported":isolation_supported(db.engine.dialect.name,value)}

def isolation_serializable(db,callback):
    return isolation_run(db,"SERIALIZABLE",callback)
