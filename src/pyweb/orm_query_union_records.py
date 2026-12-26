from sqlalchemy import union,union_all,inspect,select

def union_records(left,right,*fields,distinct=True,max_rows=1000):
    if left.model is not right.model or left.session is not right.session:raise ValueError("Query context mismatch")
    if type(max_rows) is not int or not 1<=max_rows<=10000 or type(distinct) is not bool:raise ValueError("Invalid limit")
    hidden=set(getattr(left.model,"__hidden__",()))|{"password_hash","digest","secret"}
    mapped=inspect(left.model).column_attrs
    if not 1<=len(fields)<=100 or any(not isinstance(f,str) or f not in mapped or f in hidden for f in fields) or len(set(fields))!=len(fields):raise ValueError("Invalid field")
    columns=[getattr(left.model,f).label(f) for f in fields]
    statements=[]
    for q in (left,right):
        stmt=q._select().with_only_columns(*columns,maintain_column_froms=True)
        if stmt._limit_clause is None and stmt._offset_clause is None:stmt=stmt.order_by(None)
        sub=stmt.subquery()
        statements.append(select(*(sub.c[f] for f in fields)))
    stmt=(union if distinct else union_all)(*statements).limit(max_rows+1)
    rows=left.session.execute(stmt).mappings().all()
    if len(rows)>max_rows:raise ValueError("Result exceeds limit")
    return [dict(row) for row in rows]

def set_query_statement(queries,fields,*,operation='union'):
    from sqlalchemy import intersect,except_
    if not isinstance(queries,(list,tuple)) or not 2<=len(queries)<=20 or operation not in ("union","union_all","intersect","except"): raise ValueError("Invalid set query")
    first=queries[0]
    if any(q.model is not first.model or q.session is not first.session for q in queries): raise ValueError("Query context mismatch")
    hidden=set(getattr(first.model,"__hidden__",()))|{"password_hash","digest","secret"}
    mapped=inspect(first.model).column_attrs
    if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=100 or len(set(fields))!=len(fields) or any(f not in mapped or f in hidden for f in fields): raise ValueError("Invalid fields")
    parts=[]
    for q in queries:
        stmt=q._select().with_only_columns(*(getattr(first.model,f).label(f) for f in fields),maintain_column_froms=True)
        if stmt._limit_clause is None and stmt._offset_clause is None: stmt=stmt.order_by(None)
        sub=stmt.subquery();parts.append(select(*(sub.c[f] for f in fields)))
    return {"union":union,"union_all":union_all,"intersect":intersect,"except":except_}[operation](*parts)

def set_query_records(queries,fields,*,operation='union',maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid budget")
    stmt=set_query_statement(queries,fields,operation=operation).limit(maximum+1)
    result=queries[0].session.execute(stmt).mappings()
    try:
        rows=result.all()
        if len(rows)>maximum: raise ValueError("Result exceeds budget")
        return [dict(row) for row in rows]
    finally: result.close()

def intersect_records(left,right,*fields,maximum=1000):
    return set_query_records([left,right],fields,operation="intersect",maximum=maximum)

def except_records(left,right,*fields,maximum=1000):
    return set_query_records([left,right],fields,operation="except",maximum=maximum)

def set_query_count(queries,fields,*,operation='union'):
    from sqlalchemy import func
    sub=set_query_statement(queries,fields,operation=operation).subquery()
    return queries[0].session.scalar(select(func.count()).select_from(sub))

def set_query_exists(queries,fields,*,operation='intersect'):
    return bool(queries[0].session.scalar(select(set_query_statement(queries,fields,operation=operation).exists())))

def set_query_ordered(queries,fields,order,*,operation='union',maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000 or not isinstance(order,dict) or not order or not order.keys()<=set(fields) or any(v not in ("asc","desc") for v in order.values()): raise ValueError("Invalid order or budget")
    sub=set_query_statement(queries,fields,operation=operation).subquery()
    stmt=select(sub).order_by(*(getattr(sub.c[k],v)() for k,v in order.items())).limit(maximum+1)
    result=queries[0].session.execute(stmt).mappings()
    try:
        rows=result.all()
        if len(rows)>maximum: raise ValueError("Result exceeds budget")
        return [dict(r) for r in rows]
    finally: result.close()

def set_query_values(queries,field,**options):
    return [r[field] for r in set_query_records(queries,[field],**options)]

def set_query_authorized(queries,fields,*,actor,authorize,**options):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,f) is not True for f in fields): raise PermissionError("Projection denied")
    return set_query_records(queries,fields,**options)

def set_query_overlap(left,right,*fields):
    from sqlalchemy import func
    combined=set_query_statement([left,right],fields,operation="union").subquery()
    common=set_query_statement([left,right],fields,operation="intersect").subquery()
    stmt=select(select(func.count()).select_from(combined).scalar_subquery(),select(func.count()).select_from(common).scalar_subquery())
    result=left.session.execute(stmt)
    try:a,b=result.one()
    finally:result.close()
    return {"union":a,"intersection":b,"ratio":b/a if a else 1.0}
