from itertools import islice
from collections.abc import Mapping

def _budget(maximum):
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid distinct budget")

def _field_names(fields):
    if not isinstance(fields,(tuple,list)) or not 1<=len(fields)<=20 or any(not isinstance(k,str) or not k for k in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid fields")
    return tuple(fields)

def _limited(statement):
    return any(v is not None for v in (statement._limit_clause,statement._offset_clause,statement._fetch_clause))

def distinct_values(statement, columns, *, maximum=1000):
    from sqlalchemy import select
    from sqlalchemy.sql import Select
    _budget(maximum)
    if not isinstance(statement,Select) or isinstance(columns,(str,bytes,Mapping)):raise ValueError("Expected select and column inventory")
    try:columns=tuple(islice(iter(columns),21))
    except TypeError:raise ValueError("Expected column inventory") from None
    if not 1<=len(columns)<=20:raise ValueError("Invalid distinct query")
    projected=statement.with_only_columns(*columns,maintain_column_froms=True)
    if _limited(projected):
        existing=projected._limit_clause
        value=getattr(existing,"value",None)
        if type(value) is int and value>=0:maximum=min(maximum,value)
        source=projected.subquery()
        return select(*source.c).distinct().limit(maximum)
    return projected.order_by(None).distinct().limit(maximum)

def distinct_projection(query,fields):
    from sqlalchemy import inspect
    mapped=set(inspect(query.model).column_attrs.keys())-set(getattr(query.model,"__hidden__",()))-{"password_hash","digest","secret"}
    fields=_field_names(fields)
    if not set(fields)<=mapped:raise ValueError("Invalid fields")
    return tuple(getattr(query.model,k).label(k) for k in fields)

def distinct_scoped_statement(query,fields):
    from sqlalchemy import select
    fields=_field_names(fields)
    columns=distinct_projection(query,fields)
    stmt=query._select().with_only_columns(*columns,maintain_column_froms=True)
    if not _limited(stmt):stmt=stmt.order_by(None)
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
    fields=_field_names(fields)
    sub=distinct_scoped_statement(query,fields).subquery()
    result=query.session.execute(select(sub).where(*(sub.c[k].is_not(None) for k in fields)).limit(maximum+1))
    try:rows=tuple(dict(r) for r in result.mappings())
    finally:result.close()
    if len(rows)>maximum:raise ValueError("Distinct budget exceeded")
    return rows

def distinct_require_cardinality(query,fields,maximum):
    if type(maximum) is not int or maximum<0:raise ValueError("Invalid cardinality")
    count=distinct_scoped_count(query,fields)
    if count>maximum:raise ValueError("Cardinality exceeded")
    return count

def distinct_scoped_authorized(query,fields,*,actor,authorize,**options):
    from .orm_tools import sync_call
    fields=_field_names(fields)
    distinct_projection(query,fields)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in fields):raise PermissionError("Projection denied")
    return distinct_scoped_records(query,fields,**options)

def distinct_tuple_inventory(rows,fields,*,maximum=10000):
    _budget(maximum);fields=_field_names(fields)
    if isinstance(rows,(str,bytes,Mapping)):raise ValueError("Invalid record inventory")
    try:records=tuple(islice(iter(rows),maximum+1))
    except TypeError:raise ValueError("Invalid record inventory") from None
    if len(records)>maximum or any(not isinstance(r,Mapping) or any(k not in r for k in fields) for r in records):raise ValueError("Invalid record inventory")
    return tuple(tuple(r[k] for k in fields) for r in records)

def distinct_inventory_diff(previous,current,fields,*,maximum=10000):
    fields=_field_names(fields)
    a,b=map(lambda r:distinct_tuple_inventory(r,fields,maximum=maximum),(previous,current))
    try:
        aset,bset=set(a),set(b)
        return {"added":tuple(k for k in dict.fromkeys(b) if k not in aset),"removed":tuple(k for k in dict.fromkeys(a) if k not in bset)}
    except TypeError:
        def unique_difference(left,right):
            selected=[]
            for row in left:
                if row not in right and row not in selected:selected.append(row)
            return tuple(selected)
        return {"added":unique_difference(b,a),"removed":unique_difference(a,b)}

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
