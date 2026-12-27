def lock_rows(query,*,nowait=False,skip_locked=False,shared=False,max_rows=None):
    if any(type(v) is not bool for v in (nowait,skip_locked,shared)) or (nowait and skip_locked) or (max_rows is not None and (type(max_rows) is not int or not 1<=max_rows<=10000)):raise ValueError("Invalid lock mode")
    if not query.session.in_transaction():raise RuntimeError("Transaction required")
    if query.session.get_bind().dialect.name!="postgresql":raise NotImplementedError("PostgreSQL required")
    statement=query._select()
    if max_rows is not None:
        if statement._fetch_clause is not None:raise ValueError("Explicit FETCH window cannot be replaced")
        existing=statement._limit_clause
        value=getattr(existing,"value",None)
        if existing is not None and (type(value) is not int or value<0):raise ValueError("Unsupported query limit")
        statement=statement.limit(max_rows if existing is None else min(max_rows,value))
    statement=statement.with_for_update(nowait=nowait,skip_locked=skip_locked,read=shared,of=query.model)
    result=query.session.scalars(statement)
    try:return list(result.unique())
    finally:result.close()

def lock_mode(*,nowait=False,skip_locked=False,shared=False,max_rows=None):
    if any(type(v) is not bool for v in (nowait,skip_locked,shared)) or nowait and skip_locked or max_rows is not None and (type(max_rows) is not int or not 1<=max_rows<=10000): raise ValueError("Invalid lock mode")
    return {"nowait":nowait,"skip_locked":skip_locked,"shared":shared,"max_rows":max_rows}

def require_lock_context(query):
    if not query.session.in_transaction(): raise RuntimeError("Transaction required")
    if query.session.get_bind().dialect.name!="postgresql": raise NotImplementedError("PostgreSQL required")
    return query.session

def lock_statement(query,**options):
    policy=lock_mode(**options);require_lock_context(query);statement=query._select()
    maximum=policy["max_rows"]
    if maximum is not None:
        if statement._fetch_clause is not None:raise ValueError("Explicit FETCH window cannot be replaced")
        old=statement._limit_clause;value=getattr(old,"value",None)
        if old is not None and (type(value) is not int or value<0): raise ValueError("Unsupported limit")
        statement=statement.limit(maximum if old is None else min(maximum,value))
    return statement.with_for_update(nowait=policy["nowait"],skip_locked=policy["skip_locked"],read=policy["shared"],of=query.model)

def lock_exclusive(query,*,maximum=1000):
    return lock_rows(query,max_rows=maximum)

def lock_shared(query,*,maximum=1000):
    return lock_rows(query,shared=True,max_rows=maximum)

def lock_nowait(query,*,maximum=1000,shared=False):
    return lock_rows(query,nowait=True,shared=shared,max_rows=maximum)

def lock_skip_locked(query,*,maximum=1000):
    return lock_rows(query,skip_locked=True,max_rows=maximum)

def lock_first(query,*,nowait=False,skip_locked=False,shared=False):
    rows=lock_rows(query,max_rows=1,nowait=nowait,skip_locked=skip_locked,shared=shared)
    return rows[0] if rows else None

def lock_require_one(query,*,nowait=False,shared=False):
    rows=lock_rows(query,max_rows=2,nowait=nowait,shared=shared)
    if len(rows)!=1: raise LookupError("Expected one locked row")
    return rows[0]

def lock_authorized(query,*,actor,authorize,**options):
    from .orm_tools import sync_call
    policy=lock_mode(**options)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,query.model) is not True: raise PermissionError("Lock denied")
    if policy["max_rows"] is None: policy["max_rows"]=1000
    return lock_rows(query,**policy)
