from sqlalchemy import inspect,select,text
from dataclasses import dataclass
from time import monotonic
def dialect_name(engine):return engine.dialect.name
def driver_name(engine):return engine.dialect.driver
def connection_probe(engine):
    with engine.connect() as c:return c.execute(select(1)).scalar_one()==1
def probe_latency_ms(engine):
    start=monotonic();ok=connection_probe(engine)
    return {"ok":ok,"elapsed_ms":(monotonic()-start)*1000}
def safe_probe(engine):
    from sqlalchemy.exc import SQLAlchemyError
    try:return probe_latency_ms(engine)
    except SQLAlchemyError:return {"ok":False,"elapsed_ms":None}
def pool_snapshot(engine):
    pool=engine.pool
    result={"type":type(pool).__name__}
    for name in ("size","checkedin","checkedout","overflow"):
        fn=getattr(pool,name,None)
        if callable(fn):result[name]=fn()
    return result
def transaction_active(session):return session.in_transaction()
def nested_active(session):return session.in_nested_transaction()
def pending_counts(session):return {"new":len(session.new),"dirty":len(session.dirty),"deleted":len(session.deleted)}
def identity_count(session):return len(session.identity_map)
def database_features(engine):
    dialect=engine.dialect
    return {"insert_returning":bool(dialect.insert_returning),"update_returning":bool(dialect.update_returning),"delete_returning":bool(dialect.delete_returning)}
def health_report(engine):
    return {"dialect":dialect_name(engine),"driver":driver_name(engine),"connection":safe_probe(engine),"pool":pool_snapshot(engine),"features":database_features(engine)}
