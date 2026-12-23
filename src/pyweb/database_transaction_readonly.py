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

def readonly_row_budget(limit):
    if type(limit) is not int or not 1<=limit<=10000:raise ValueError('Invalid row budget')
    return limit

def readonly_bound_statement(statement,limit):
    statement=readonly_select(statement);limit=readonly_row_budget(limit);clause=statement._limit_clause;size=getattr(clause,'value',None)
    if clause is not None and (type(size) is not int or size<0):raise ValueError('Expected literal limit')
    return statement.limit(min(size,limit+1) if clause is not None else limit+1)

def readonly_query_plan(queries,*,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=100 or not isinstance(queries,dict) or not 1<=len(queries)<=maximum or any(not isinstance(k,str) or not k for k in queries):raise ValueError('Invalid query inventory')
    result={}
    for key,entry in queries.items():
        if not isinstance(entry,dict) or set(entry)-{'statement','parameters','limit'} or 'statement' not in entry or not isinstance(entry.get('parameters',{}),dict):raise ValueError('Invalid query entry')
        result[key]={'statement':readonly_select(entry['statement']),'parameters':dict(entry.get('parameters',{})),'limit':readonly_row_budget(entry.get('limit',1000))}
    return result

def readonly_execute_rows(session,statement,parameters=None,*,limit=1000):
    readonly_require(session);stmt=readonly_bound_statement(statement,limit)
    if parameters is not None and not isinstance(parameters,dict):raise ValueError('Invalid parameters')
    rows=session.execute(stmt,parameters or {}).mappings().all()
    if len(rows)>limit:raise ValueError('Row limit exceeded')
    return [dict(row) for row in rows]

def readonly_batch(db,queries,*,maximum=100,max_total_rows=10000):
    plan=readonly_query_plan(queries,maximum=maximum)
    if type(max_total_rows) is not int or not 1<=max_total_rows<=100000:raise ValueError('Invalid total row budget')
    with readonly_transaction(db) as session:
        result={};total=0
        for key,entry in plan.items():
            rows=readonly_execute_rows(session,**entry);total+=len(rows)
            if total>max_total_rows:raise ValueError('Total row budget exceeded')
            result[key]=rows
        return result

def readonly_batch_report(results):
    if not isinstance(results,dict) or any(not isinstance(k,str) or not isinstance(v,list) or any(not isinstance(row,dict) for row in v) for k,v in results.items()):raise ValueError('Invalid batch results')
    return {'queries':len(results),'rows':sum(map(len,results.values())),'counts':{k:len(v) for k,v in results.items()}}

def readonly_scalar_row(rows):
    if not isinstance(rows,list) or len(rows)!=1 or not isinstance(rows[0],dict) or len(rows[0])!=1:raise ValueError('Expected one scalar')
    return next(iter(rows[0].values()))

def readonly_batch_scalars(db,queries,**options):
    plan=readonly_query_plan(queries);rows=readonly_batch(db,{k:{**v,'limit':1} for k,v in plan.items()},**options)
    return {k:readonly_scalar_row(v) for k,v in rows.items()}

def readonly_batch_require_counts(results,expected):
    report=readonly_batch_report(results)
    if not isinstance(expected,dict) or expected.keys()!=results.keys() or any(type(v) is not int or v<0 for v in expected.values()):raise ValueError('Invalid expected counts')
    if report['counts']!=expected:raise RuntimeError('Unexpected query row counts')
    return report

def readonly_batch_map(db,queries,callback,**options):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError('Callback required')
    rows=readonly_batch(db,queries,**options)
    return {k:sync_call(callback,k,v) for k,v in rows.items()}
