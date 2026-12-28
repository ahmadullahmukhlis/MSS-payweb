def lock_rows(query,**options):
    statement=lock_statement(query,**options)
    result=query.session.scalars(statement)
    try:return list(result.unique())
    finally:result.close()

def lock_mode(*,nowait=False,skip_locked=False,shared=False,max_rows=None,key_share=False):
    if any(type(v) is not bool for v in (nowait,skip_locked,shared,key_share)) or nowait and skip_locked or max_rows is not None and (type(max_rows) is not int or not 1<=max_rows<=10000):raise ValueError("Invalid lock mode")
    return {"nowait":nowait,"skip_locked":skip_locked,"shared":shared,"max_rows":max_rows,"key_share":key_share}

def require_lock_context(query):
    if not query.session.in_transaction() or getattr(query.session,"is_active",True) is not True:raise RuntimeError("Active transaction required")
    if query.session.get_bind().dialect.name!="postgresql": raise NotImplementedError("PostgreSQL required")
    return query.session

def lock_statement(query,**options):
    policy=lock_mode(**options);require_lock_context(query);statement=query._select()
    if statement._for_update_arg is not None:raise ValueError("Query already specifies a row lock")
    maximum=policy["max_rows"]
    if maximum is not None:
        if statement._fetch_clause is not None:raise ValueError("Explicit FETCH window cannot be replaced")
        old=statement._limit_clause;value=getattr(old,"value",None)
        if old is not None and (type(value) is not int or value<0): raise ValueError("Unsupported limit")
        statement=statement.limit(maximum if old is None else min(maximum,value))
    return statement.with_for_update(nowait=policy["nowait"],skip_locked=policy["skip_locked"],read=policy["shared"],key_share=policy["key_share"],of=query.model)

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

def lock_key_share(query,*,maximum=1000,nowait=False):
    return lock_rows(query,shared=True,key_share=True,max_rows=maximum,nowait=nowait)

def lock_no_key_update(query,*,maximum=1000,skip_locked=False):
    return lock_rows(query,key_share=True,max_rows=maximum,skip_locked=skip_locked)

def lock_authorized_rows(query,*,actor,authorize,maximum=1000,**options):
    """Authorize every selected locked row before exposing the batch."""
    from .orm_tools import sync_call
    if actor is None or not callable(authorize):raise PermissionError("Lock denied")
    policy=lock_mode(max_rows=maximum,**options)
    rows=lock_rows(query,**policy)
    if any(sync_call(authorize,actor,row) is not True for row in rows):raise PermissionError("Lock denied")
    return rows
