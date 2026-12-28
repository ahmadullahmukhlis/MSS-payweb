from sqlalchemy import union,union_all,inspect,select

def union_records(left,right,*fields,distinct=True,max_rows=1000):
    if type(distinct) is not bool:raise ValueError("Invalid distinct policy")
    return set_query_records((left,right),fields,operation="union" if distinct else "union_all",maximum=max_rows)

def _selection(queries,fields):
    if not isinstance(queries,(list,tuple)) or not 2<=len(queries)<=20:raise ValueError("Invalid set query")
    queries=tuple(queries)
    first=queries[0]
    if any(q.model is not first.model or q.session is not first.session for q in queries):raise ValueError("Query context mismatch")
    hidden=set(getattr(first.model,"__hidden__",()))|{"password_hash","digest","secret"}
    mapped=inspect(first.model).column_attrs
    if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=100 or any(not isinstance(f,str) or f not in mapped or f in hidden for f in fields) or len(set(fields))!=len(fields):raise ValueError("Invalid fields")
    return queries,tuple(fields)

def set_query_statement(queries,fields,*,operation='union'):
    from sqlalchemy import intersect,except_
    if operation not in ("union","union_all","intersect","except"):raise ValueError("Invalid set operation")
    queries,fields=_selection(queries,fields)
    first=queries[0]
    parts=[]
    for q in queries:
        stmt=q._select().with_only_columns(*(getattr(first.model,f).label(f) for f in fields),maintain_column_froms=True)
        if all(getattr(stmt,k,None) is None for k in ("_limit_clause","_offset_clause","_fetch_clause")):stmt=stmt.order_by(None)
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
    result=queries[0].session.execute(select(func.count()).select_from(sub))
    try:return result.scalar_one()
    finally:result.close()

def set_query_exists(queries,fields,*,operation='intersect'):
    statement=set_query_statement(queries,fields,operation=operation)
    result=queries[0].session.execute(select(statement.exists()))
    try:return bool(result.scalar_one())
    finally:result.close()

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
    queries,fields=_selection(queries,fields)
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

def set_query_page(queries,fields,order,*,operation="union",page=1,size=50):
    """Return a deterministic page of a set projection.

    Use every selected field as a tie breaker. Duplicate UNION ALL rows
    are indistinguishable in the returned projection.
    """
    from sqlalchemy import func,case
    queries,fields=_selection(queries,fields)
    if type(page) is not int or not 1<=page<=1000000 or type(size) is not int or not 1<=size<=500:raise ValueError("Invalid page")
    if not isinstance(order,dict) or not order or any(k not in fields or v not in ("asc","desc") for k,v in order.items()):raise ValueError("Invalid order")
    order={**order,**{k:"asc" for k in fields if k not in order}}
    source=set_query_statement(queries,fields,operation=operation).subquery()
    ordering=[]
    for key,direction in order.items():
        col=source.c[key]
        ordering.extend((case((col.is_(None),1),else_=0),getattr(col,direction)()))
    session=queries[0].session
    count=session.execute(select(func.count()).select_from(source))
    try:total=count.scalar_one()
    finally:count.close()
    result=session.execute(select(source).order_by(*ordering).offset((page-1)*size).limit(size)).mappings()
    try:rows=[dict(row) for row in result]
    finally:result.close()
    return {"data":rows,"total":total,"page":page,"size":size,"has_more":page*size<total}
