def distinct_values(statement, columns, *, maximum=1000):
    from itertools import islice
    if isinstance(columns,(str,bytes)):raise ValueError('Expected column inventory')
    columns=tuple(islice(columns,21))
    if not columns or len(columns)>20 or type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid distinct query")
    existing=statement._limit_clause
    if existing is not None:
        value=getattr(existing,'value',None)
        if type(value) is not int:raise ValueError('Unsupported dynamic limit')
        maximum=min(maximum,value)
    return statement.with_only_columns(*columns,maintain_column_froms=True).order_by(None).distinct().limit(maximum)

def distinct_projection(query,fields):
    from sqlalchemy import inspect
    mapped=set(inspect(query.model).column_attrs.keys())-set(getattr(query.model,"__hidden__",()))-{"password_hash","digest","secret"}
    if not isinstance(fields,(tuple,list)) or not 1<=len(fields)<=20 or len(set(fields))!=len(fields) or not set(fields)<=mapped:raise ValueError("Invalid fields")
    return tuple(getattr(query.model,k).label(k) for k in fields)

def distinct_scoped_statement(query,fields):
    from sqlalchemy import select
    columns=distinct_projection(query,fields)
    stmt=query._select().with_only_columns(*columns,maintain_column_froms=True)
    if stmt._limit_clause is None and stmt._offset_clause is None:stmt=stmt.order_by(None)
    scoped=stmt.subquery()
    return select(*(scoped.c[k] for k in fields)).distinct()

def distinct_scoped_records(query,fields,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid budget")
    stmt=distinct_scoped_statement(query,fields).limit(maximum+1)
    result=query.session.execute(stmt)
    try:rows=result.mappings().all()
    finally:result.close()
    if len(rows)>maximum:raise ValueError("Distinct budget exceeded")
    return tuple(dict(r) for r in rows)

def distinct_scoped_count(query,fields):
    from sqlalchemy import select,func
    return query.session.scalar(select(func.count()).select_from(distinct_scoped_statement(query,fields).subquery()))

def distinct_nonnull_records(query,fields,*,maximum=1000):
    from sqlalchemy import select
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid budget")
    sub=distinct_scoped_statement(query,fields).subquery()
    rows=query.session.execute(select(sub).where(*(sub.c[k].is_not(None) for k in fields)).limit(maximum+1)).mappings().all()
    if len(rows)>maximum:raise ValueError("Distinct budget exceeded")
    return tuple(dict(r) for r in rows)

def distinct_require_cardinality(query,fields,maximum):
    if type(maximum) is not int or maximum<0:raise ValueError("Invalid cardinality")
    count=distinct_scoped_count(query,fields)
    if count>maximum:raise ValueError("Cardinality exceeded")
    return count

def distinct_scoped_authorized(query,fields,*,actor,authorize,**options):
    from .orm_tools import sync_call
    distinct_projection(query,fields)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in fields):raise PermissionError("Projection denied")
    return distinct_scoped_records(query,fields,**options)

def distinct_tuple_inventory(rows,fields):
    return tuple(tuple(r[k] for k in fields) for r in rows)

def distinct_inventory_diff(previous,current,fields):
    a,b=map(lambda r:distinct_tuple_inventory(r,fields),(previous,current))
    return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b)}

def distinct_scoped_report(query,fields,**options):
    rows=distinct_scoped_records(query,fields,**options)
    return {"records":rows,"count":len(rows),"null_rows":sum(any(v is None for v in r.values()) for r in rows)}


def distinct_scoped_page(query,fields,*,page=1,per_page=50,nulls_first=False):
    """Page distinct combinations without widening the original query scope."""
    from sqlalchemy import select,func,case
    if type(page) is not int or page<1 or type(per_page) is not int or not 1<=per_page<=1000 or type(nulls_first) is not bool:
        raise ValueError("Invalid distinct page")
    offset=(page-1)*per_page
    if offset>1000000:raise ValueError("Page offset exceeds budget")
    source=distinct_scoped_statement(query,fields).subquery()
    order=[]
    for field in fields:
        column=source.c[field]
        order.extend((case((column.is_(None),0 if nulls_first else 1),else_=1 if nulls_first else 0),column.asc()))
    total=query.session.scalar(select(func.count()).select_from(source))
    result=query.session.execute(select(source).order_by(*order).offset(offset).limit(per_page))
    try:rows=tuple(dict(row) for row in result.mappings())
    finally:result.close()
    return {"data":rows,"total":total,"page":page,"per_page":per_page,
            "last_page":max(1,(total+per_page-1)//per_page),"has_next":offset+per_page<total}
