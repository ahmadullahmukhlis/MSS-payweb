def project_columns(statement, columns, requested):
    if isinstance(requested,str): raise TypeError("Expected field collection")
    fields=tuple(requested)
    if not fields or len(fields)>100 or len(set(fields))!=len(fields) or any(f not in columns for f in fields):
        raise ValueError("Invalid projection")
    return statement.with_only_columns(*(columns[f] for f in fields),maintain_column_froms=True)

def projection_inventory(columns,requested):
    from itertools import islice
    if isinstance(requested,(str,bytes)): raise TypeError("Expected fields")
    fields=tuple(islice(requested,101))
    if not 1<=len(fields)<=100 or any(not isinstance(f,str) or f not in columns for f in fields) or len(set(fields))!=len(fields): raise ValueError("Invalid projection")
    return fields

def projection_aliases(statement,columns,aliases):
    if not isinstance(aliases,dict) or not 1<=len(aliases)<=100 or any(not isinstance(k,str) or not k.isidentifier() or len(k)>63 or not isinstance(v,str) or v not in columns for k,v in aliases.items()): raise ValueError("Invalid aliases")
    return statement.with_only_columns(*(columns[v].label(k) for k,v in aliases.items()),maintain_column_froms=True)

def projection_exclude(statement,columns,excluded):
    if not isinstance(excluded,(list,tuple)) or not set(excluded)<=set(columns.keys()): raise ValueError("Invalid exclusions")
    return project_columns(statement,columns,[k for k in columns.keys() if k not in excluded])

def projection_authorized(statement,columns,requested,*,actor,authorize):
    from .orm_tools import sync_call
    fields=projection_inventory(columns,requested)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,f) is not True for f in fields): raise PermissionError("Projection denied")
    return project_columns(statement,columns,fields)

def projection_records(session,statement,*,maximum=1000):
    from .orm_query_exists import query_count
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid budget")
    from sqlalchemy import select
    result=session.execute(select(statement.subquery()).limit(maximum+1)).mappings()
    try:
        rows=result.fetchmany(maximum+1)
        if len(rows)>maximum: raise ValueError("Projection exceeds budget")
        return [dict(row) for row in rows]
    finally: result.close()

def projection_defaults(statement,columns,defaults):
    from sqlalchemy import func
    if not isinstance(defaults,dict) or not 1<=len(defaults)<=100 or not defaults.keys()<=set(columns.keys()) or any(v is None for v in defaults.values()): raise ValueError("Invalid defaults")
    return statement.with_only_columns(*(func.coalesce(columns[k],v).label(k) for k,v in defaults.items()),maintain_column_froms=True)

def projection_distinct(statement,columns,requested):
    return project_columns(statement,columns,projection_inventory(columns,requested)).distinct()

def projection_order(statement,columns,order):
    if not isinstance(order,dict) or not 1<=len(order)<=20 or not order.keys()<=set(columns.keys()) or any(v not in ("asc","desc") for v in order.values()): raise ValueError("Invalid order")
    return statement.order_by(*(getattr(columns[k],v)() for k,v in order.items()))

def projection_require_fields(records,fields):
    if not isinstance(fields,(tuple,list)) or not fields or len(set(fields))!=len(fields): raise ValueError("Invalid fields")
    for row in records:
        if not isinstance(row,dict) or set(row)!=set(fields): raise ValueError("Projection mismatch")
    return True

def projection_field_types(records,types):
    if not isinstance(types,dict) or any(not isinstance(t,type) for t in types.values()): raise ValueError("Invalid types")
    for row in records:
        if any(k not in row or type(row[k]) is not t for k,t in types.items()): raise ValueError("Projection type mismatch")
    return True
