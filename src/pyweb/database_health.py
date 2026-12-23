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

def connection_ready(engine,*,maximum_ms=None):
    if maximum_ms is not None:
        import math
        if type(maximum_ms) not in (int,float) or not math.isfinite(maximum_ms) or maximum_ms<0:raise ValueError("Invalid latency limit")
    result=safe_probe(engine)
    return result["ok"] and (maximum_ms is None or result["elapsed_ms"]<=maximum_ms)

def session_clean(session):
    return not any(pending_counts(session).values())

def session_report(session):
    return {"active":transaction_active(session),"nested":nested_active(session),"pending":pending_counts(session),"identity_count":identity_count(session)}

def require_clean_session(session):
    if not session_clean(session) or transaction_active(session):raise RuntimeError("Session is not clean")
    return session

def pool_utilization(engine):
    data=pool_snapshot(engine)
    size=data.get("size");checkedout=data.get("checkedout")
    return checkedout/size if type(size) is int and size>0 and type(checkedout) is int else None

def supports_features(engine,*names):
    features=database_features(engine)
    if any(name not in features for name in names):raise ValueError("Unknown database feature")
    return all(features[name] for name in names)

def missing_features(engine,names):
    features=database_features(engine)
    if any(name not in features for name in names):raise ValueError("Unknown database feature")
    return tuple(name for name in names if not features[name])

def required_tables_ready(engine,names,schema=None):
    from sqlalchemy.exc import SQLAlchemyError
    try:return set(names)<=set(inspect(engine).get_table_names(schema=schema))
    except SQLAlchemyError:return False

def readiness_report(engine,*,required_tables=(),required_features=(),schema=None):
    connected=connection_ready(engine)
    tables=required_tables_ready(engine,required_tables,schema) if connected else False
    features=supports_features(engine,*required_features)
    return {"ready":connected and tables and features,"connection":connected,"tables":tables,"features":features}

def database_identity(engine):
    return {"dialect":dialect_name(engine),"driver":driver_name(engine),"pool":type(engine.pool).__name__}

def session_pending_total(session):
    return sum(pending_counts(session).values())

def session_usable(session):
    return bool(session.is_active)

def session_readiness(session):
    return {"usable":session_usable(session),"clean":session_clean(session),"transaction":transaction_active(session),"nested":nested_active(session)}

def require_idle_session(session):
    if not session_usable(session) or transaction_active(session) or nested_active(session) or not session_clean(session):
        raise RuntimeError("Usable idle session required")
    return session

def database_tables(engine,*,schema=None,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid table budget")
    tables=inspect(engine).get_table_names(schema=schema)
    if len(tables)>maximum: raise ValueError("Table budget exceeded")
    return tuple(sorted(tables))

def missing_tables(engine,required,*,schema=None,maximum=1000):
    from itertools import islice
    if isinstance(required,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid table inventory")
    rows=tuple(islice(required,maximum+1))
    if len(rows)>maximum or any(not isinstance(v,str) or not v for v in rows): raise ValueError("Invalid table inventory")
    available=set(database_tables(engine,schema=schema,maximum=maximum))
    return tuple(v for v in dict.fromkeys(rows) if v not in available)

def database_columns(engine,table,*,schema=None,maximum=1000):
    if not isinstance(table,str) or not table or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid column inventory")
    columns=inspect(engine).get_columns(table,schema=schema)
    if len(columns)>maximum: raise ValueError("Column budget exceeded")
    return tuple(c["name"] for c in columns)

def database_schema_report(engine,required,*,schema=None):
    from collections.abc import Mapping
    if not isinstance(required,Mapping) or len(required)>100: raise ValueError("Invalid schema requirement")
    available=set(database_tables(engine,schema=schema))
    missing={}
    for table,columns in required.items():
        if not isinstance(table,str) or not isinstance(columns,(list,tuple)) or len(columns)>1000 or any(not isinstance(v,str) or not v for v in columns): raise ValueError("Invalid required columns")
        if table not in available: missing[table]=None
        else:
            names=set(database_columns(engine,table,schema=schema))
            absent=tuple(v for v in dict.fromkeys(columns) if v not in names)
            if absent: missing[table]=absent
    return {"ready":not missing,"missing":missing}

def database_pool_budget(engine,*,maximum_utilization=1.0):
    import math
    if type(maximum_utilization) not in (int,float) or not math.isfinite(maximum_utilization) or maximum_utilization<0: raise ValueError("Invalid utilization")
    current=pool_utilization(engine)
    return {"utilization":current,"ready":None if current is None else current<=maximum_utilization}

def database_readiness_inventory(engines,*,maximum_ms=None):
    from collections.abc import Mapping
    if not isinstance(engines,Mapping) or not 1<=len(engines)<=100 or any(not isinstance(k,str) or not k for k in engines): raise ValueError("Invalid database inventory")
    return {name:{"ready":connection_ready(engine,maximum_ms=maximum_ms),**database_identity(engine)} for name,engine in engines.items()}


def probe_samples(engine,*,count=3):
    if type(count) is not int or not 1<=count<=20:
        raise ValueError("Invalid probe count")
    return tuple(safe_probe(engine) for _ in range(count))

def probe_summary(samples):
    import math
    from statistics import median
    if not isinstance(samples,(list,tuple)) or not 1<=len(samples)<=20:
        raise ValueError("Invalid samples")
    values=[]
    for row in samples:
        if not isinstance(row,dict) or type(row.get("ok")) is not bool:
            raise ValueError("Invalid probe sample")
        if row["ok"]:
            value=row.get("elapsed_ms")
            if type(value) not in (float,int) or not math.isfinite(value) or value<0:
                raise ValueError("Invalid probe duration")
            values.append(value)
    return {"count":len(samples),"successful":len(values),"failed":len(samples)-len(values),"median_ms":median(values) if values else None,"maximum_ms":max(values) if values else None}

def sampled_readiness(engine,*,count=3,minimum_successes=None,maximum_ms=None):
    import math
    if type(count) is not int or not 1<=count<=20:
        raise ValueError("Invalid probe count")
    minimum=count if minimum_successes is None else minimum_successes
    if type(minimum) is not int or not 1<=minimum<=count or maximum_ms is not None and (type(maximum_ms) not in (float,int) or not math.isfinite(maximum_ms) or maximum_ms<0):
        raise ValueError("Invalid readiness policy")
    report=probe_summary(probe_samples(engine,count=count))
    return {**report,"ready":report["successful"]>=minimum and (maximum_ms is None or report["maximum_ms"]<=maximum_ms)}

def require_database_ready(engine,*,required_tables=(),required_features=(),schema=None):
    report=readiness_report(engine,required_tables=required_tables,required_features=required_features,schema=schema)
    if not report["ready"]:
        raise RuntimeError("Database readiness requirements failed")
    return report

def pool_headroom(engine):
    snapshot=pool_snapshot(engine)
    size,checkedout=snapshot.get("size"),snapshot.get("checkedout")
    return max(0,size-checkedout) if type(size) is int and type(checkedout) is int else None

def schema_ready_for(engine,required,*,schema=None):
    return database_schema_report(engine,required,schema=schema)["ready"]

def require_schema(engine,required,*,schema=None):
    report=database_schema_report(engine,required,schema=schema)
    if not report["ready"]:
        raise RuntimeError("Database schema requirements failed")
    return report

def session_pending_types(session):
    from collections import Counter
    return {name:dict(Counter(type(row).__name__ for row in rows)) for name,rows in (("new",session.new),("dirty",session.dirty),("deleted",session.deleted))}

def readiness_checks(engine,*,required_tables=(),required_features=(),maximum_ms=None,schema=None):
    from .health_registry import HealthChecks
    names,features=tuple(required_tables),tuple(required_features)
    checks=HealthChecks()
    checks.register("database_connection",lambda:connection_ready(engine,maximum_ms=maximum_ms))
    checks.register("database_tables",lambda:required_tables_ready(engine,names,schema))
    checks.register("database_features",lambda:supports_features(engine,*features))
    return checks

def require_readiness_inventory(engines,*,maximum_ms=None):
    report=database_readiness_inventory(engines,maximum_ms=maximum_ms)
    if not all(row["ready"] for row in report.values()):
        raise RuntimeError("Database inventory not ready")
    return report
