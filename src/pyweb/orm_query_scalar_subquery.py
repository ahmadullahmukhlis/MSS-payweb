from sqlalchemy import inspect
from itertools import islice

def scalar_subquery(query,field,*,single_row=False,correlate=None):
    if not isinstance(field,str) or field not in inspect(query.model).column_attrs:raise ValueError("Unknown mapped field")
    if type(single_row) is not bool:raise ValueError("Invalid scalar policy")
    stmt=query._select().with_only_columns(getattr(query.model,field),maintain_column_froms=True)
    if single_row:
        if stmt._fetch_clause is not None:raise ValueError("Explicit FETCH window cannot be replaced")
        old=stmt._limit_clause
        value=getattr(old,"value",None)
        if old is not None and (type(value) is not int or value<0):raise ValueError("Unsupported query limit")
        stmt=stmt.limit(1 if old is None else min(1,value))
    if correlate is not None:
        if isinstance(correlate,(str,bytes)):raise ValueError("Invalid correlation targets")
        items=tuple(islice(correlate,33))
        if len(items)>32:raise ValueError("Too many correlation targets")
        stmt=stmt.correlate(*items) if items else stmt.correlate(None)
    return stmt.scalar_subquery()

def scalar_visible_fields(query):
    return tuple(k for k in inspect(query.model).column_attrs.keys() if k not in set(getattr(query.model,"__hidden__",()))|{"password_hash","digest","secret"})

def scalar_checked(query,field,**options):
    if field not in scalar_visible_fields(query): raise PermissionError("Projection denied")
    return scalar_subquery(query,field,**options)

def scalar_value(query,field,**options):
    from sqlalchemy import select
    return query.session.scalar(select(scalar_checked(query,field,**options)))

def scalar_default(query,field,default,**options):
    from sqlalchemy import func
    return func.coalesce(scalar_checked(query,field,**options),default)

def scalar_compare(query,field,operator,value,**options):
    from operator import eq,ne,lt,le,gt,ge
    ops={"eq":eq,"ne":ne,"lt":lt,"le":le,"gt":gt,"ge":ge}
    if operator not in ops: raise ValueError("Invalid comparison")
    return ops[operator](scalar_checked(query,field,**options),value)

def scalar_is_null(query,field,**options):
    return scalar_checked(query,field,**options).is_(None)

def scalar_projection(statement,query,fields,**options):
    if not isinstance(fields,dict) or not 1<=len(fields)<=20 or any(not isinstance(k,str) or not k.isidentifier() for k in fields): raise ValueError("Invalid aliases")
    return statement.add_columns(*(scalar_checked(query,f,**options).label(k) for k,f in fields.items()))

def scalar_authorized(query,field,*,actor,authorize,**options):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,field) is not True: raise PermissionError("Projection denied")
    return scalar_checked(query,field,**options)

def scalar_aggregate(query,field,operation):
    from sqlalchemy import select,func
    if field not in scalar_visible_fields(query) or operation not in ("min","max","sum","avg","count"): raise ValueError("Invalid aggregate")
    sub=query._select().with_only_columns(getattr(query.model,field).label(field),maintain_column_froms=True).subquery()
    return select(getattr(func,operation)(sub.c[field])).scalar_subquery()

def scalar_require_one(query,field):
    if field not in scalar_visible_fields(query): raise PermissionError("Projection denied")
    stmt=query._select().with_only_columns(getattr(query.model,field),maintain_column_froms=True)
    result=query.session.execute(stmt)
    try:
        rows=result.fetchmany(2)
        if len(rows)!=1: raise LookupError("Expected exactly one row")
        return rows[0][0]
    finally: result.close()


def scalar_optional_one(query,field,*,default=None):
    """Return the sole value or default for no rows; reject multiple rows."""
    if field not in scalar_visible_fields(query):raise PermissionError("Projection denied")
    stmt=query._select().with_only_columns(getattr(query.model,field),maintain_column_froms=True)
    result=query.session.execute(stmt)
    try:
        rows=result.fetchmany(2)
        if len(rows)>1:raise LookupError("Expected at most one row")
        return rows[0][0] if rows else default
    finally:result.close()
